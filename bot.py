import asyncio
import logging
import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from config import TELEGRAM_BOT_TOKEN, HF_API_TOKEN

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

# Hugging Face API endpoint для бесплатной модели
API_URL = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium"
headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}

user_contexts = {}
MAX_CONTEXT = 5

async def query_hf(prompt, chat_id):
    context = user_contexts.get(chat_id, [])
    context_str = "\n".join(context[-MAX_CONTEXT:])
    full_prompt = f"{context_str}\nUser: {prompt}\nAssistant:"
    
    async with aiohttp.ClientSession() as session:
        async with session.post(API_URL, headers=headers, json={"inputs": full_prompt}) as resp:
            if resp.status == 200:
                result = await resp.json()
                return result[0]['generated_text'].split("Assistant:")[-1].strip()
            return "Ошибка API"

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("🤖 Привет! Я тестовый бот. Отправь сообщение!")

@dp.message(Command("clear"))
async def cmd_clear(message: types.Message):
    user_contexts[message.chat.id] = []
    await message.answer("История очищена!")

@dp.message()
async def handle_message(message: types.Message):
    chat_id = message.chat.id
    if chat_id not in user_contexts:
        user_contexts[chat_id] = []
    
    user_contexts[chat_id].append(f"User: {message.text}")
    if len(user_contexts[chat_id]) > MAX_CONTEXT:
        user_contexts[chat_id].pop(0)
    
    try:
        reply = await query_hf(message.text, chat_id)
        user_contexts[chat_id].append(f"Assistant: {reply}")
        await message.answer(reply[:4000])
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Извините, ошибка API. Попробуйте позже.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
