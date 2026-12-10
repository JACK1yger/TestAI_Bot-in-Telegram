import os
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher

from app.handlers import router  # Импортируем обработчики

# Загружаем переменные окружения
load_dotenv()

async def main():
    bot = Bot(token=os.getenv('TG_TOKEN'))  # Получаем токен из переменных окружения
    dp = Dispatcher()  # Создаем объект Dispatcher
    dp.include_router(router)  # Подключаем маршруты
    await dp.start_polling(bot)  # Запуск бота

if __name__ == '__main__':
    try:
        asyncio.run(main())  # Запуск асинхронной функции
    except KeyboardInterrupt:
        print("Бот выключен")
