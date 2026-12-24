"""Optional, static adapters for specialist Lua/Luau deobfuscators.

The external tools parse source files; this module never evaluates the submitted script.
"""
import asyncio
import os
import re
import shutil
import tempfile
from pathlib import Path

MAX_ENGINE_OUTPUT = int(os.getenv("MAX_ENGINE_OUTPUT_BYTES", "2000000"))
ENGINE_TIMEOUT = int(os.getenv("ENGINE_TIMEOUT_SECONDS", "45"))


def detect_engine(source: str) -> tuple[str | None, str | None]:
    """Return (engine key, human-readable profile) only for recognizable layouts."""
    text = source[:2_000_000]
    if re.search(r"\b(?:WeAreDevs|WAD[-_ ]?deobf|WAD\s*v?1\.0)\b", text, re.I):
        return "wad", "WeAreDevs WAD"
    if re.search(r"\b(?:Prometheus|Vmify|EncryptStrings|createClosure\d*)\b", text, re.I):
        return "unprom", "Prometheus / Vmify"
    return None, None


async def _run_cli(command: list[str], timeout: int) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=os.getcwd(),
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        raise TimeoutError(f"انتهت مهلة المحرك بعد {timeout} ثانية.")
    if len(stdout) + len(stderr) > MAX_ENGINE_OUTPUT:
        raise ValueError("تجاوز سجل المحرك الحد المسموح.")
    return proc.returncode if proc.returncode is not None else 0, stdout.decode("utf-8", "replace"), stderr.decode("utf-8", "replace")


async def run_engine(source: str, engine: str) -> tuple[str | None, str]:
    """Run a recognized installed static CLI. No shell and no script execution."""
    command_name = {"wad": "wad-deobf", "unprom": "unprom"}.get(engine)
    executable = shutil.which(command_name) if command_name else None
    if not executable:
        return None, f"محرك {engine} غير مثبت؛ ثبّت الاعتماديات من requirements.txt."
    with tempfile.TemporaryDirectory(prefix="noxrift-") as temp:
        root = Path(temp)
        input_path = root / "input.lua"
        output_path = root / "output.lua"
        input_path.write_text(source, encoding="utf-8")
        if engine == "wad":
            args = [executable, str(input_path), "-o", str(output_path)]
        elif engine == "unprom":
            args = [executable, str(input_path), "-o", str(output_path), "--devirt", "lift"]
        else:
            return None, "محرك غير معروف."
        code, stdout, stderr = await _run_cli(args, ENGINE_TIMEOUT)
        if not output_path.is_file():
            detail = (stderr or stdout).strip()[:700]
            return None, f"لم يُنتج المحرك ملفاً (exit {code}). {detail}"
        raw = output_path.read_bytes()
        if not raw or len(raw) > MAX_ENGINE_OUTPUT:
            return None, "الناتج فارغ أو تجاوز حد حجم الناتج."
        try:
            result = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None, "أنتج المحرك ملفاً غير نصي؛ لم يتم إرساله ككود Lua."
        if not result.strip():
            return None, "أعاد المحرك ناتجاً فارغاً."
        return result, f"نجح محرك {engine} المتخصص. راجع الناتج؛ قد تبقى أجزاء غير مستعادة."


def available_engines() -> dict[str, bool]:
    return {
        "wad": shutil.which("wad-deobf") is not None,
        "unprom": shutil.which("unprom") is not None,
    }
