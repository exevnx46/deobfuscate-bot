import os
import logging
import re
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from engine import detect_language, detect_obfuscation, analyze_code, deobfuscate_code, clean_code

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
MAX_BYTES = int(os.getenv("MAX_FILE_BYTES", "500000"))
MAX_OUTPUT = int(os.getenv("MAX_OUTPUT_CHARS", "180000"))
AI_ENABLED = os.getenv("AI_ENABLED", "false").lower() == "true"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("noxrift")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


def safe_name(name: str, suffix: str = ".txt") -> str:
    stem = Path(name).stem[:60] or "script"
    return f"{stem}_result{suffix}"


async def read_attachment(attachment: discord.Attachment) -> str:
    if attachment.size > MAX_BYTES:
        raise ValueError(f"الملف أكبر من الحد المسموح ({MAX_BYTES // 1000} KB).")
    raw = await attachment.read()
    if len(raw) > MAX_BYTES:
        raise ValueError("حجم الملف بعد التحميل تجاوز الحد المسموح.")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace")


async def get_source(interaction: discord.Interaction, attachment: discord.Attachment | None, code: str | None):
    if attachment:
        return await read_attachment(attachment), attachment.filename
    if code and code.strip():
        return code, "pasted_script.txt"
    raise ValueError("أرفق ملفاً أو الصق الكود في خيار code.")


async def send_result(interaction: discord.Interaction, content: str, filename: str, summary: str, color: int = 0xB91C1C, prefix: str = "Deobfuscated by NoxRift\nhttps://discord.gg/35RgDFXAV\n\n"):
    content = content[:MAX_OUTPUT]
    data = discord.File(fp=__import__("io").BytesIO(content.encode("utf-8")), filename=filename)
    embed = discord.Embed(title="NoxRift Deobfuscator", description=prefix + summary[:4000], color=color)
    await interaction.followup.send(embed=embed, file=data, ephemeral=True)


@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        log.info("Logged in as %s; synced %d commands", bot.user, len(synced))
    except Exception:
        log.exception("Command sync failed")
    log.info("Bot ready.")


@bot.tree.command(name="detect", description="اكتشاف اللغة ومؤشرات التشويش")
@app_commands.describe(file="ملف Lua/Luau/JS/Python", code="الصق جزءاً من الكود")
async def detect(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(interaction, file, code)
        lang = detect_language(source, name)
        result = detect_obfuscation(source, lang)
        embed = discord.Embed(title="نتيجة الاكتشاف", color=0xB91C1C)
        embed.add_field(name="اللغة المحتملة", value=lang, inline=True)
        embed.add_field(name="مؤشر التشويش", value=f"{result['score']}/100", inline=True)
        embed.add_field(name="مؤشرات", value="\n".join(f"• {x}" for x in result["signals"]) or "لم تُكتشف مؤشرات واضحة", inline=False)
        embed.set_footer(text="الفحص استدلالي وليس إثباتاً لنوع أداة التشويش.")
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"تعذر الفحص: {e}", ephemeral=True)


@bot.tree.command(name="analyze", description="تحليل بنية السكربت ومؤشرات المخاطر")
@app_commands.describe(file="ملف السكربت", code="الصق جزءاً من الكود")
async def analyze(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(interaction, file, code)
        lang = detect_language(source, name)
        report = analyze_code(source, lang)
        embed = discord.Embed(title="تحليل السكربت", color=0xB91C1C)
        embed.add_field(name="اللغة", value=lang, inline=True)
        embed.add_field(name="عدد الأسطر", value=str(report["lines"]), inline=True)
        embed.add_field(name="الحجم", value=f"{len(source.encode('utf-8')):,} bytes", inline=True)
        embed.add_field(name="ملاحظات", value="\n".join(f"• {x}" for x in report["notes"]) or "لا توجد ملاحظات واضحة", inline=False)
        embed.set_footer(text="لا يتم تشغيل السكربت أو تقييم سلامته بشكل قطعي.")
        await interaction.followup.send(embed=embed, ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"تعذر التحليل: {e}", ephemeral=True)


@bot.tree.command(name="clean", description="تنظيف تنسيق الكود دون ادعاء فك التشويش")
@app_commands.describe(file="ملف السكربت", code="الصق الكود")
async def clean(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(interaction, file, code)
        lang = detect_language(source, name)
        output = clean_code(source, lang)
        success_color = 0x2ECC71
        await send_result(interaction, output, safe_name(name, Path(name).suffix or ".txt"),
                          f"تم تنظيف التنسيق الأساسي. اللغة المكتشفة: {lang}. لم يتم تنفيذ الكود.", success_color)
    except Exception as e:
        await interaction.followup.send(f"تعذر التنظيف: {e}", ephemeral=True)


@bot.tree.command(name="deobfuscate", description="محاولة فك التشويش محلياً مع تحليل AI اختياري")
@app_commands.describe(file="ملف السكربت", code="الصق الكود")
async def deobfuscate(interaction: discord.Interaction, file: discord.Attachment | None = None, code: str | None = None):
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        source, name = await get_source(interaction, file, code)
        lang = detect_language(source, name)
        # Handle simple Base64 strings directly for better results
        if "base64Encoded" in source:
            try:
                import base64
                # Search for the string value inside quotes
                match = re.search(r'["\']([A-Za-z0-9+/=]{4,})["\']', source)
                if match:
                    encoded = match.group(1)
                    decoded = base64.b64decode(encoded).decode('utf-8', errors='replace')
                    output = decoded
                    notes = ["تم فك ترميز Base64 بنجاح."]
                else:
                    output, notes = await deobfuscate_code(source, lang, ai_enabled=AI_ENABLED)
            except Exception:
                output, notes = await deobfuscate_code(source, lang, ai_enabled=AI_ENABLED)
        else:
            output, notes = await deobfuscate_code(source, lang, ai_enabled=AI_ENABLED)

        note_text = "\n".join(f"• {n}" for n in notes) or "اكتملت التحويلات الآمنة الأساسية."
        success_color = 0x2ECC71 if notes else 0xE74C3C
        await send_result(interaction, output, safe_name(name, Path(name).suffix or ".txt"),
                          f"اللغة: {lang}\n{note_text}\n\nتنبيه: النتيجة تقريبية؛ راجعها يدوياً قبل استخدامها.", success_color)
    except Exception as e:
        log.exception("Deobfuscation failed")
        await interaction.followup.send(f"تعذر فك التشويش: {e}", ephemeral=True)


if not TOKEN:
    raise SystemExit("ضع DISCORD_TOKEN داخل ملف .env أولاً.")
bot.run(TOKEN)
