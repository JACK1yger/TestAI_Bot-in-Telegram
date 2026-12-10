from pathlib import Path

from aiogram import Router
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from app.generators import gpt4  # Подключаем функцию для общения с GPT

router = Router()
PHOTOS = Path(__file__).resolve().parent.parent / "Source"

# Пример списка товаров
catalog_items = [
    {"name": "Кровать 1", "price": "10 000₽", "description": "Удобная и стильная кровать.", "photo_path": "Bed1.jpg"},
    {"name": "Кровать 2", "price": "12 000₽", "description": "Кровать с ортопедическим матрасом.", "photo_path": "Bed2.jpg"},
    {"name": "Кровать 3", "price": "8 000₽", "description": "Бюджетная модель с минималистичным дизайном.", "photo_path": "Bed3.jpg"},
    {"name": "Кровать 4", "price": "15 000₽", "description": "Модель премиум класса с изысканным дизайном.", "photo_path": "Bed4.jpg"},
    {"name": "Кровать 5", "price": "9 000₽", "description": "Простая и комфортная кровать для любой комнаты.", "photo_path": "Bed5.jpg"},
]

# Обработчик команды "/start"
@router.message(Command("start"))
async def start_message(message: Message):
    await message.answer("Добро пожаловать в магазин SleepOn! Выберите действие из меню ниже.\nЧтобы задать вопрос, напишите: Консультация и ваш вопрос",
        reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📋 Каталог")]], resize_keyboard=True))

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

# Обработчик для запроса в GPT
@router.message(lambda message: message.text)
async def handle_gpt_query(message: Message):
    user_question = message.text.removeprefix("Консультация").strip()
    if not user_question:
        await message.answer("Напишите ваш вопрос.")
        return
    gpt_response = await gpt4(user_question)  # Запрос к GPT
    await message.answer(gpt_response[:4096])
