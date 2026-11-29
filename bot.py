import os
import logging
import tempfile
from pathlib import Path

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)
from telegram.error import TelegramError

from epub_handler import translate_epub

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    level=os.getenv("LOG_LEVEL", "INFO"),
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
PORT = int(os.getenv("PORT", "10000"))
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "change-this-secret")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بك في بوت ترجمة EPUB إلى العربية 📚\n\n"
        "أرسل ملف EPUB وسأحاول ترجمته مع الحفاظ على الفصول والتنسيق.\n"
        "ملاحظة: الترجمة تعتمد على حدود الاستخدام المتاحة لمحرك الترجمة."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "طريقة الاستخدام:\n"
        "1) أرسل ملفاً بامتداد .epub\n"
        "2) انتظر انتهاء الترجمة\n"
        "3) سأرسل لك ملف EPUB الناتج.\n\n"
        "أرسل /start للبدء."
    )



async def process_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    doc = message.document
    max_bytes = int(os.getenv("MAX_FILE_MB", "20")) * 1024 * 1024
    status = await message.reply_text("استلمت الرواية. أجهّزها للترجمة…")
    with tempfile.TemporaryDirectory() as temp_dir:
        source = Path(temp_dir) / "source.epub"
        output = Path(temp_dir) / "translated_ar.epub"
        try:
            tg_file = await context.bot.get_file(doc.file_id)
            await tg_file.download_to_drive(custom_path=source)
            await status.edit_text("بدأت الترجمة. قد يستغرق ذلك وقتاً حسب حجم الرواية…")
            await translate_epub(
                input_path=source,
                output_path=output,
                api_key=GEMINI_API_KEY,
            )
            await status.edit_text("اكتملت الترجمة. أرسل الملف الآن…")
            with output.open("rb") as f:
                await message.reply_document(
                    document=f,
                    filename=f"{Path(doc.file_name).stem}_ar.epub",
                    caption="اكتملت ترجمة الملف إلى العربية 📚"
                )
            await status.delete()
        except Exception as exc:
            logger.exception("EPUB translation failed")
            safe_msg = str(exc)[:700]
            await status.edit_text(
                "تعذرت ترجمة الملف.\n"
                f"التفاصيل: {safe_msg}\n\n"
                "إذا كانت المشكلة من حدود API، انتظر قليلاً ثم أعد المحاولة."
            )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    doc = message.document
    if not doc or not (doc.file_name or "").lower().endswith(".epub"):
        await message.reply_text("من فضلك أرسل ملفاً بامتداد EPUB.")
        return

    max_bytes = int(os.getenv("MAX_FILE_MB", "20")) * 1024 * 1024
    if doc.file_size and doc.file_size > max_bytes:
        await message.reply_text(
            f"حجم الملف أكبر من الحد الحالي ({max_bytes // (1024*1024)} MB)."
        )
        return

    # Process outside the webhook request so Telegram receives a quick acknowledgement.
    context.application.create_task(process_document(update, context))


def main():
    if not BOT_TOKEN or not GEMINI_API_KEY:
        raise RuntimeError("Set BOT_TOKEN and GEMINI_API_KEY environment variables.")

    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_document))

    # Render free web services require an HTTP listener. PTB webhook mode is used.
    if not PUBLIC_URL:
        raise RuntimeError(
            "RENDER_EXTERNAL_URL is missing. Deploy this app as a Render Web Service."
        )

    application.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=WEBHOOK_SECRET,
        webhook_url=f"{PUBLIC_URL}/{WEBHOOK_SECRET}",
        drop_pending_updates=True,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
