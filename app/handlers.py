import asyncio
from collections import defaultdict

from aiogram import Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import Message

from app.formatting import split_text, to_html
from app.generators import ask
from app.memory import clear_history

router = Router()

# Один запрос за раз от одного пользователя, чтобы не путался порядок в памяти
locks = defaultdict(asyncio.Lock)


@router.message(Command("start"))
async def start_message(message: Message):
    await message.answer(
        "Привет! Я помощник-программист. Опишите задачу или пришлите код, "
        "и я помогу его написать, исправить или объяснить.\n\n"
        "Я помню наш разговор. Команда /reset очищает память."
    )


@router.message(Command("reset"))
async def reset_memory(message: Message):
    await clear_history(message.from_user.id)
    await message.answer("Память диалога очищена.")


async def keep_typing(bot, chat_id):
    # индикатор «печатает…» живёт 5 секунд, поэтому обновляем его
    while True:
        await bot.send_chat_action(chat_id, "typing")
        await asyncio.sleep(4)


async def send_chunk(message: Message, chunk: str):
    try:
        await message.answer(to_html(chunk), parse_mode="HTML")
    except TelegramBadRequest:
        await message.answer(chunk, parse_mode=None)  # запасной вариант без форматирования


# Любой текст идёт к ИИ. Этот обработчик должен стоять последним в файле!
@router.message(lambda message: message.text)
async def handle_question(message: Message):
    async with locks[message.from_user.id]:
        typing = asyncio.create_task(keep_typing(message.bot, message.chat.id))
        try:
            answer = await ask(message.text, message.from_user.id)
        finally:
            typing.cancel()
        for chunk in split_text(answer):
            await send_chunk(message, chunk)