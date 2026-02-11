import os
import re
import httpx
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
if not TELEGRAM_TOKEN:
    raise RuntimeError(
        "Нет TELEGRAM_TOKEN. Запусти:\n"
        "export TELEGRAM_TOKEN='ТОКЕН_ОТ_BOTFATHER'"
    )

ADMINS = {804519118}

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"

FAQ = {
    "что такое chatgpt": "ChatGPT — это чат-бот на основе ИИ, который умеет отвечать на вопросы.",
    "кто ты": "Я учебный бот 🤖. Могу отвечать на частые вопросы и подключён к ИИ.",
    "как дела": "Нормально 😄 А у тебя как?",
    "привет": "Салам! 👋 Напиши /help чтобы увидеть команды.",
    "hello": "Hi! 👋 Type /help to see what I can do.",
}

def normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    return text

async def ask_ollama(user_text: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": "Отвечай по-русски, кратко и по делу."},
            {"role": "user", "content": user_text},
        ],
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(OLLAMA_URL, json=payload)
        r.raise_for_status()
        return r.json()["message"]["content"]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 👋\n"
        "Я бот с локальным ИИ.\n"
        "Задай вопрос — я отвечу."
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start — начать\n"
        "/help — помощь\n\n"
        "Можно просто писать текст 👇"
    )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    key = normalize(text)

    if key in FAQ:
        await update.message.reply_text(FAQ[key])
        return

    try:
        await update.message.chat.send_action("typing")
        answer = await ask_ollama(text)
    except Exception as e:
        answer = f"Ошибка при обращении к ИИ:\n{e}"

    await update.message.reply_text(answer)


def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print("🤖 Бот запущен")
    app.run_polling()

if __name__ == "__main__":
    main()
