import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from check_data import build_report

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_CHAT_ID = int(os.getenv("TELEGRAM_CHAT_ID"))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Data quality bot. Commands:\n"
        "/report - run data quality checks and show the results"
    )

async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ALLOWED_CHAT_ID:
        return
    await update.message.reply_text("Running data quality checks...")
    await update.message.reply_text(build_report())

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("report", report))
app.add_handler(CommandHandler("start", start))
app.run_polling()