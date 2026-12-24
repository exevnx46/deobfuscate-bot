import os
import logging
import io
from pathlib import Path
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv
from engine import detect_language, detect_obfuscation, analyze_code, deobfuscate_code, clean_code

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
def env_int(name, default):
    try:
        value = int(os.getenv(name, str(default)))
        return value if value > 0 else default
    except (TypeError, ValueError):
        return default
MAX_BYTES = env_int("MAX_FILE_BYTES", 500000)
MAX_OUTPUT = env_int("MAX_OUTPUT_CHARS", 180000)
AI_ENABLED = os.getenv("AI_ENABLED", "false").lower() in {"true", "1", "yes"}
INVITE = os.getenv("DISCORD_INVITE", "").strip()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("noxrift")
bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())

def safe_name(name):
    return f"{Path(name).stem[:60] or 'script'}_result{Path(name).suffix or '.txt'}"

async def get_source(file, code):
    if file:
        if file.size > MAX_BYTES:
            raise ValueError(f"الملف أكبر من الحد المسموح ({MAX_BYTES // 1000} KB).")
        raw = await file.read()
        if len(raw) > MAX_BYTES:
            raise ValueError("حجم الملف بعد التحميل تجاوز الحد المسموح.")
        try:
            return raw.decode("utf-8-sig"), file.filename
        except UnicodeDecodeError as exc:
            raise ValueError("يجب أن يكون الملف نصياً بترميز UTF-8.") from exc
    if code and code.strip():
        return code, "pasted_script.txt"
    raise ValueError("أرفق ملفاً أو الصق الكود في خيار code.")

async def send_error(interaction, message):
    await interaction.followup.send(message[:1900], ephemeral=True)

async def send_result(interaction, content, filename, summary, color):
    truncated = len(content) > MAX_OUTPUT
    if truncated:
        content = content[:MAX_OUTPUT]
        summary += "\nتم اختصار الملف بسبب MAX_OUTPUT_CHARS."
    prefix = "NoxRift Deobfuscator"
    if INVITE:
        prefix += "\n" + INVITE
    embed = discord.Embed(title="NoxRift Deobfuscator", description=(prefix + "\n\n" + summary)[:4096], color=color)
    await interaction.followup.send(embed=embed, file=discord.File(io.BytesIO(content.encode("utf-8")), filename=filename), ephemeral=True)

@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        log.info("Logged in as %s; synced %d commands", bot.user, len(synced))
    except Exception:
        log.exception("Command sync failed")

@bot.tree.command(name="detect", description="اكتشاف اللغة ومؤشرات التشويش")
@app_commands.describe(file="ملف Lua/Luau/JS/Python", code="الصق جزءاً من الكود")
async def detect(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(file, code)
        lang = detect_language(source, name)
        result = detect_obfuscation(source, lang)
        embed = discord.Embed(title="نتيجة الاكتشاف", color=0xB91C1C)
        embed.add_field(name="اللغة المحتملة", value=lang, inline=True)
        embed.add_field(name="مؤشر التشويش", value=f"{result['score']}/100", inline=True)
        embed.add_field(name="مؤشرات", value="\n".join("• " + x for x in result["signals"])[:1024] or "لم تُكتشف مؤشرات واضحة", inline=False)
        embed.set_footer(text="الفحص استدلالي وليس إثباتاً لنوع أداة التشويش.")
        await interaction.followup.send(embed=embed, ephemeral=True)
    except ValueError as exc:
        await send_error(interaction, str(exc))
    except Exception:
        log.exception("Detection failed")
        await send_error(interaction, "حدث خطأ غير متوقع أثناء الفحص.")

@bot.tree.command(name="analyze", description="تحليل بنية السكربت ومؤشرات المخاطر")
@app_commands.describe(file="ملف السكربت", code="الصق جزءاً من الكود")
async def analyze(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(file, code)
        lang = detect_language(source, name)
        report = analyze_code(source, lang)
        embed = discord.Embed(title="تحليل السكربت", color=0xB91C1C)
        embed.add_field(name="اللغة", value=lang, inline=True)
        embed.add_field(name="عدد الأسطر", value=str(report["lines"]), inline=True)
        embed.add_field(name="الحجم", value=f"{len(source.encode('utf-8')):,} bytes", inline=True)
        embed.add_field(name="ملاحظات", value="\n".join("• " + x for x in report["notes"])[:1024] or "لا توجد ملاحظات واضحة", inline=False)
        await interaction.followup.send(embed=embed, ephemeral=True)
    except ValueError as exc:
        await send_error(interaction, str(exc))
    except Exception:
        log.exception("Analysis failed")
        await send_error(interaction, "حدث خطأ غير متوقع أثناء التحليل.")

@bot.tree.command(name="clean", description="تنظيف تنسيق الكود دون ادعاء فك التشويش")
@app_commands.describe(file="ملف السكربت", code="الصق الكود")
async def clean(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(file, code)
        lang = detect_language(source, name)
        output = clean_code(source, lang)
        await send_result(interaction, output, safe_name(name), f"تم تنظيف التنسيق فقط. اللغة: {lang}. لم يتم فك التشويش أو تشغيل الكود.", 0x2ECC71)
    except ValueError as exc:
        await send_error(interaction, str(exc))
    except Exception:
        log.exception("Clean failed")
        await send_error(interaction, "حدث خطأ غير متوقع أثناء التنظيف.")

@bot.tree.command(name="deobfuscate", description="محاولة فك التشويش محلياً مع تحليل AI اختياري")
@app_commands.describe(file="ملف السكربت", code="الصق الكود")
async def deobfuscate(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(file, code)
        lang = detect_language(source, name)
        output, notes = await deobfuscate_code(source, lang, ai_enabled=AI_ENABLED)
        changed = output.strip() != source.strip()
        summary = f"اللغة: {lang}\nالحالة: {'تم تطبيق تحويل' if changed else 'لم يحدث تغيير'}\n"
        summary += "\n".join("• " + note for note in notes)
        summary += "\n\nراجع النتيجة يدوياً قبل استخدامها."
        await send_result(interaction, output, safe_name(name), summary, 0x2ECC71 if changed else 0xE67E22)
    except ValueError as exc:
        await send_error(interaction, str(exc))
    except Exception:
        log.exception("Deobfuscation failed")
        await send_error(interaction, "حدث خطأ غير متوقع أثناء محاولة فك التشويش.")

if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("ضع DISCORD_TOKEN داخل ملف .env أولاً.")
    bot.run(TOKEN)
