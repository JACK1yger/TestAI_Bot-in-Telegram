import os
import re
import logging
import asyncio

from dotenv import load_dotenv
from openai import AsyncOpenAI, APIStatusError, RateLimitError

from app import memory

load_dotenv()
logging.basicConfig(level=logging.INFO)

client = AsyncOpenAI(
    api_key=os.getenv("AI_TOKEN"),
    base_url="https://api.groq.com/openai/v1",
    timeout=120.0,
    max_retries=0,
)

MODEL = os.getenv("AI_MODEL", "qwen/qwen3.8-27b")

SYSTEM = {
    "role": "system",
    "content": (
        "Ты опытный программист-помощник в Telegram. Пиши рабочий, аккуратный код "
        "и поясняй кратко. Весь код оформляй блоками Markdown с указанием языка, "
        "например ```python. Не используй заголовки через # и таблицы. "
        "Отвечай на языке пользователя. Если задача неясна, задай один уточняющий "
        "вопрос. При правке кода показывай изменённые места, а если файл небольшой, "
        "целиком. Не выдумывай несуществующие функции и библиотеки: если не уверен, "
        "так и скажи. Помни контекст разговора."
    ),
}


def clean(text: str) -> str:
    # убираем блок рассуждений модели, если он попал в ответ
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


async def ask(question: str, user_id: int) -> str:
    history = await memory.get_history(user_id)
    messages = [SYSTEM, *history, {"role": "user", "content": question}]
    logging.info(f"Question to Groq ({MODEL}), user {user_id}, history {len(history)}")

    delays = [2, 5, 10]

    for attempt in range(4):
        try:
            response = await client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.3,
                max_completion_tokens=4096,
            )
            choice = response.choices[0]
            answer = clean(choice.message.content or "")
            if not answer:
                logging.warning("Groq returned an empty response")
                break

            await memory.add_exchange(user_id, question, answer)

            if choice.finish_reason == "length":
                answer += "\n\n⚠️ Ответ обрезан по лимиту. Напишите «продолжай»."
            return answer

        except RateLimitError as e:
            logging.error(f"Groq rate limit exceeded: {e}")
            if attempt < 3:
                await asyncio.sleep(delays[attempt])
                continue
            break

        except APIStatusError as e:
            logging.error(f"Groq API error: HTTP {e.status_code}; Response: {e.response.text}")
            if e.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                await asyncio.sleep(delays[attempt])
                continue
            break

        except Exception:
            logging.exception("Unexpected Groq error")
            break

    return "Сервис ИИ временно недоступен. Попробуйте позже."