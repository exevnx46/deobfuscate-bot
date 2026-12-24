import ast
import base64
import binascii
import json
import os
import re
from typing import Tuple

LANGS = ("Lua", "Luau", "JavaScript", "Python")


def detect_language(source: str, filename: str = "") -> str:
    ext = os.path.splitext(filename.lower())[1]
    by_ext = {".lua": "Lua", ".luau": "Luau", ".js": "JavaScript", ".mjs": "JavaScript",
              ".cjs": "JavaScript", ".py": "Python"}
    if ext in by_ext:
        return by_ext[ext]
    checks = [
        ("Python", [r"^\s*def\s+\w+\s*\(", r"^\s*import\s+\w+", r"^\s*from\s+\w+\s+import"]),
        ("JavaScript", [r"\b(const|let|var)\s+\w+", r"=>", r"\bfunction\s+\w*\s*\("]),
        ("Luau", [r"\btype\s+\w+\s*=", r"\bexport\s+type\b", r"\bgame:GetService"]),
        ("Lua", [r"\blocal\s+function\b", r"\blocal\s+\w+\s*=", r"\bend\b"]),
    ]
    scores = [(lang, sum(bool(re.search(p, source, re.M)) for p in pats)) for lang, pats in checks]
    return max(scores, key=lambda x: x[1])[0] if max(scores, key=lambda x: x[1])[1] else "Unknown"


def detect_obfuscation(source: str, lang: str) -> dict:
    signals = []
    patterns = [
        (r"\\x[0-9a-fA-F]{2}|\\u[0-9a-fA-F]{4}", "تسلسلات هروب hex/unicode"),
        (r"\b(atob|btoa)\s*\(", "ترميز Base64 في JavaScript"),
        (r"\b(loadstring|load)\s*\(", "تحميل أو تنفيذ نص ديناميكي (Lua)"),
        (r"\b(eval|Function)\s*\(", "تقييم ديناميكي للكود"),
        (r"\b(ord|chr)\s*\(", "تحويلات أحرف قد تُستخدم لإخفاء النصوص"),
        (r"\b(_0x[a-fA-F0-9]{3,}|\bl\s*\[\s*['\"])", "أسماء متغيرات أو فهارس غير واضحة"),
        (r"\b(base64|b64decode|fromCharCode)\b", "مؤشرات ترميز أو إعادة بناء نص"),
        (r"\bwhile\s+true\s+do\b|\bwhile\s*\(\s*!!\[\]\s*\)", "حلقة تحكم غير معتادة"),
    ]
    for pattern, label in patterns:
        if re.search(pattern, source, re.I):
            signals.append(label)
    compact = len(re.sub(r"\s+", "", source))
    if compact > 300 and len(source.splitlines()) <= 3:
        signals.append("كود مضغوط في عدد قليل من الأسطر")
    if re.search(r"[A-Za-z0-9+/]{160,}={0,2}", source):
        signals.append("سلسلة طويلة تشبه Base64")
    score = min(100, len(signals) * 15 + (15 if compact > 300 and len(source.splitlines()) <= 3 else 0))
    return {"score": score, "signals": signals}


def analyze_code(source: str, lang: str) -> dict:
    notes = []
    if re.search(r"\beval\s*\(|\bexec\s*\(|\bloadstring\s*\(", source):
        notes.append("يحتوي على استدعاءات تنفيذ ديناميكي؛ افحصها قبل التشغيل.")
    if re.search(r"\bos\.(system|popen)|subprocess\.(run|Popen)|child_process", source):
        notes.append("يحتوي على واجهات تشغيل أوامر النظام.")
    if re.search(r"\bhttps?://", source):
        notes.append("يحتوي على روابط إنترنت.")
    if len(source) > 100_000:
        notes.append("الملف كبير؛ قد تكون بعض التحويلات محدودة.")
    if lang == "Python":
        try:
            ast.parse(source)
            notes.append("بنية Python قابلة للتحليل النحوي.")
        except SyntaxError as e:
            notes.append(f"تعذر تحليل Python نحوياً عند السطر {e.lineno}: {e.msg}.")
    return {"lines": source.count("\n") + 1, "notes": notes}


def _decode_base64_literals(source: str) -> tuple[str, int]:
    # Decode only explicit Base64 decoder calls or clearly named Base64 variables.
    patterns = [
        re.compile(r"""(?:atob|Buffer\.from)\s*\(\s*(['"])([A-Za-z0-9+/]{12,}={0,2})\1(?:\s*,\s*['"]base64['"])?\s*\)"""),
        re.compile(r"""(?P<prefix>\b(?:local\s+)?[A-Za-z_]\w*(?:base64|b64|encoded)[A-Za-z_0-9]*\s*=\s*)(?P<quote>['"])(?P<token>[A-Za-z0-9+/]{8,}={0,2})(?P=quote)""", re.I),
    ]
    count = 0

    def repl(m):
        nonlocal count
        token = m.group("token") if "token" in m.groupdict() else m.group(2)
        try:
            decoded_bytes = base64.b64decode(token, validate=True)
            decoded = decoded_bytes.decode("utf-8")
            if any(ord(c) < 9 or 13 < ord(c) < 32 for c in decoded):
                return m.group(0)
            count += 1
            replacement = json.dumps(decoded, ensure_ascii=False)
            if "prefix" in m.groupdict():
                return m.group("prefix") + replacement
            return replacement
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return m.group(0)

    for pattern in patterns:
        source = pattern.sub(repl, source)
    return source, count


def _decode_js_hex_escapes(source: str) -> tuple[str, int]:
    # Conservative: converts only literal \xNN sequences inside quoted strings.
    count = 0
    pattern = re.compile(r"""(['"])(?:\\x[0-9a-fA-F]{2}|\\u[0-9a-fA-F]{4}|[^\\])*?\1""")
    def repl(m):
        nonlocal count
        s = m.group(0)
        try:
            decoded = re.sub(r"\\x([0-9a-fA-F]{2})", lambda x: chr(int(x.group(1), 16)), s)
            decoded = re.sub(r"\\u([0-9a-fA-F]{4})", lambda x: chr(int(x.group(1), 16)), decoded)
            if decoded != s:
                count += 1
            return decoded
        except Exception:
            return s
    return pattern.sub(repl, source), count


def clean_code(source: str, lang: str) -> str:
    # Safe whitespace cleanup only; deliberately avoids rewriting semantics.
    source = source.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in source.split("\n")]
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n"


async def _ai_explain_or_transform(source: str, lang: str) -> tuple[str | None, str | None]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    if not api_key:
        return None, "لم يتم إعداد OPENAI_API_KEY؛ تم استخدام المحرك المحلي فقط."
    try:
        import aiohttp
        prompt = (
            "You are a source-code readability assistant. Analyze the supplied code and perform "
            "only conservative, semantics-preserving deobfuscation. Do not execute it, do not add "
            "functionality, do not remove security checks, and do not invent missing source. "
            "If exact recovery is impossible, preserve the code and explain uncertainty in comments. "
            "Return only the transformed source code. Language: " + lang + "\n\nCODE:\n" + source
        )
        timeout = aiohttp.ClientTimeout(total=90)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                base_url + "/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "temperature": 0, "messages": [
                    {"role": "system", "content": "You transform source code conservatively. Never execute code."},
                    {"role": "user", "content": prompt}
                ]},
            ) as resp:
                if resp.status >= 400:
                    body = (await resp.text())[:500]
                    return None, f"تعذر استخدام AI (HTTP {resp.status}): {body}"
                data = await resp.json()
                result = data["choices"][0]["message"]["content"]
                result = re.sub(r"^\s*```(?:\w+)?\s*|\s*```\s*$", "", result.strip(), flags=re.I)
                if not result.strip():
                    return None, "أعاد AI نتيجة فارغة؛ تم الاحتفاظ بالنسخة المحلية."
                return result, "تمت إضافة مراجعة AI. راجع التغييرات يدوياً."
    except Exception as e:
        return None, f"تعذر اتصال AI: {type(e).__name__}: {e}"


async def deobfuscate_code(source: str, lang: str, ai_enabled: bool = False) -> Tuple[str, list[str]]:
    output = source
    notes = []
    output, b64_count = _decode_base64_literals(output)
    if b64_count:
        notes.append(f"تم فك {b64_count} نص Base64 واضح داخل استدعاءات معروفة.")
    if lang == "JavaScript":
        output, escape_count = _decode_js_hex_escapes(output)
        if escape_count:
            notes.append(f"تم تحويل {escape_count} سلسلة تحتوي على هروب hex/unicode.")
    if ai_enabled:
        ai_output, ai_note = await _ai_explain_or_transform(output, lang)
        if ai_output:
            output = ai_output
        if ai_note:
            notes.append(ai_note)
    else:
        notes.append("AI معطل حالياً؛ فعّله في .env بعد إعداد مفتاح API.")
    if output == source:
        notes.append("لم يتم العثور على تحويل آمن معروف. قد يتطلب هذا النوع تحليل VM أو أدوات متخصصة.")
    notes.append("لم يتم تشغيل السكربت مطلقاً؛ جميع المعالجات نصية فقط.")
    return clean_code(output, lang), notes


# Optional specialist engines. Kept behind a narrow adapter so an unavailable or
# unsupported engine never produces a fabricated "success" result.
_basic_deobfuscate_code = deobfuscate_code


async def deobfuscate_code(source: str, lang: str, ai_enabled: bool = False) -> Tuple[str, list[str]]:
    if lang in ("Lua", "Luau"):
        try:
            from external_engines import detect_engine, run_engine
            engine_key, engine_label = detect_engine(source)
            if engine_key:
                specialized, engine_note = await run_engine(source, engine_key)
                if specialized is not None and specialized.strip() and specialized != source:
                    notes = [
                        f"تم التعرف على بنية {engine_label}.",
                        engine_note,
                        "لم يتم تشغيل السكربت؛ تمت المعالجة بواسطة محلل ثابت.",
                    ]
                    return clean_code(specialized, lang), notes
                fallback, notes = await _basic_deobfuscate_code(source, lang, ai_enabled)
                notes.insert(0, f"تم التعرف على {engine_label}، لكن المحرك المتخصص لم ينتج تحويلاً؛ {engine_note}")
                return fallback, notes
        except Exception as exc:
            # Preserve the existing safe pipeline if an optional adapter fails.
            fallback, notes = await _basic_deobfuscate_code(source, lang, ai_enabled)
            notes.insert(0, f"تعذر تشغيل المحرك المتخصص: {type(exc).__name__}: {exc}")
            return fallback, notes
    return await _basic_deobfuscate_code(source, lang, ai_enabled)
