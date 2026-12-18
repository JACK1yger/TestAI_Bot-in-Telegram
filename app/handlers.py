from pathlib import Path

from aiogram import Router
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command

from app.data import catalog_items  # Список товаров
from app.generators import gpt4, history  # ИИ и память диалогов

router = Router()
PHOTOS = Path(__file__).resolve().parent.parent / "Source"


# Обработчик команды "/start"
@router.message(Command("start"))
async def start_message(message: Message):
    await message.answer(
        "Добро пожаловать в магазин SleepOn! Выберите действие из меню ниже.\n"
        "Чтобы задать вопрос, просто напишите его в чат.\n"
        "Команда /reset очищает память диалога.",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📋 Каталог")]], resize_keyboard=True),
    )


# Обработчик команды "/reset" (очистка памяти диалога)
@router.message(Command("reset"))
async def reset_memory(message: Message):
    history.pop(message.from_user.id, None)
    await message.answer("Память диалога очищена.")


# Обработчик для кнопки "Каталог"
@router.message(lambda message: message.text == "📋 Каталог")
async def show_catalog(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{item['name']} — {item['price']}", callback_data=f"item_{item['name']}")]
        for item in catalog_items
    ])
    await message.answer("📋 Наш ассортимент:", reply_markup=keyboard)


# Обработчик для клика по товару
@router.callback_query(lambda callback_query: callback_query.data.startswith("item_"))
async def view_item_details(callback_query):
    item_name = callback_query.data.split("_")[1]
    item = next(item for item in catalog_items if item["name"] == item_name)

    photo = FSInputFile(PHOTOS / item["photo_path"])

    # Отправляем фото с деталями
    await callback_query.message.answer_photo(
        photo=photo,
        caption=f"{item['name']}\nЦена: {item['price']}\nОписание: {item['description']}"
    )
    await callback_query.answer()


# Обработчик для запроса в ИИ (любой текст). Должен стоять последним в файле!
@router.message(lambda message: message.text)
async def handle_gpt_query(message: Message):
    user_question = message.text.removeprefix("Консультация").strip()
    if not user_question:
        await message.answer("Напишите ваш вопрос.")
        return
    await message.bot.send_chat_action(message.chat.id, "typing")  # «печатает…»
    gpt_response = await gpt4(user_question, message.from_user.id)  # Запрос к ИИ
    await message.answer(gpt_response[:4096])