import os
import re
import logging
import asyncio
from collections import defaultdict, deque

from dotenv import load_dotenv
from openai import AsyncOpenAI, APIStatusError, RateLimitError

from app.data import catalog_items

load_dotenv()
logging.basicConfig(level=logging.INFO)

client = AsyncOpenAI(
    api_key=os.getenv("AI_TOKEN"),
    base_url="https://api.groq.com/openai/v1",
    timeout=60.0,
    max_retries=0,
)

MODEL = os.getenv("AI_MODEL", "qwen/qwen3.8-27b")

# Что бот знает о магазине
catalog_text = "\n".join(
    f"- {i['name']}: {i['price']}. {i['description']}" for i in catalog_items
)
SYSTEM = {
    "role": "system",
    "content": (
        "Ты консультант мебельного магазина SleepOn. Отвечай по-русски, "
        "дружелюбно и кратко. Помогай выбрать кровать из каталога ниже. "
        "Называй только товары и цены из каталога, ничего не выдумывай. "
        "Если вопрос не про мебель или данных нет, честно скажи об этом.\n\n"
        f"Каталог:\n{catalog_text}"
    ),
}

# Память: последние 20 сообщений на каждого пользователя
history = defaultdict(lambda: deque(maxlen=20))


def clean(text: str) -> str:
    # убираем блок рассуждений модели, если он попал в ответ
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


async def gpt4(question: str, user_id: int):
    h = history[user_id]
    h.append({"role": "user", "content": question})
    logging.info(f"Sending question to Groq ({MODEL}), user {user_id}")

    delays = [2, 5, 10]

    for attempt in range(4):
        try:
            response = await client.chat.completions.create(
                model=MODEL,
                messages=[SYSTEM, *h],
                temperature=0.7,
                max_completion_tokens=2048,
            )

            answer = clean(response.choices[0].message.content or "")
            if not answer:
                logging.warning("Groq returned an empty response")
                break

            h.append({"role": "assistant", "content": answer})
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

    h.pop()  # не оставляем в памяти вопрос без ответа
    return "Сервис ИИ временно недоступен. Попробуйте позже."