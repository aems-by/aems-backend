from telegram import Update, Bot
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
import asyncio

from config import get_settings

settings = get_settings()

token: str = settings.telegram_bot_token
bot_username: str = settings.telegram_bot_username


async def send_file_to_telegram(file, message: str):
    try:
        bot = Bot(token=token)
        await bot.send_document(chat_id="-1002023704630", message_thread_id=6207, caption=message, document=file)
        print("message sent")
    except Exception as e:
        print(e)


async def send_message_to_telegram(message: str):
    try:
        bot = Bot(token=token)
        await bot.sendMessage(chat_id="-1002023704630", message_thread_id=6207, text=message)
        print("message sent")
    except Exception as e:
        print(e)
