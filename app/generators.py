
import os
import logging
import asyncio

from dotenv import load_dotenv
from openai import AsyncOpenAI, APIStatusError, RateLimitError

load_dotenv()

logging.basicConfig(level=logging.INFO)

# Groq API client
client = AsyncOpenAI(
    api_key=os.getenv("AI_TOKEN"),
    base_url="https://api.groq.com/openai/v1",
    timeout=60.0,
    max_retries=0
)

# AI model
MODEL = os.getenv("AI_MODEL", "qwen/qwen3.8-27b")   #openai/gpt-oss-120b


async def gpt4(question: str):
    logging.info(f"Sending question to Groq ({MODEL})")

    delays = [2, 5, 10]

    for attempt in range(4):
        try:
            response = await client.chat.completions.create(
                model=MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": question
                    }
                ],
                temperature=0.7,
                max_completion_tokens=1024
            )

            answer = response.choices[0].message.content

            if not answer:
                logging.warning("Groq returned an empty response")
                return "ИИ вернул пустой ответ."

            return answer.strip()

        except RateLimitError as e:
            logging.error(f"Groq rate limit exceeded: {e}")

            if attempt < 3:
                delay = delays[attempt]
                logging.warning(f"Retrying in {delay} seconds...")
                await asyncio.sleep(delay)
                continue

            break

        except APIStatusError as e:
            logging.error(
                f"Groq API error: HTTP {e.status_code}; "
                f"Response: {e.response.text}"
            )

            if e.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                delay = delays[attempt]
                logging.warning(f"Retrying in {delay} seconds...")
                await asyncio.sleep(delay)
                continue

            break

        except Exception:
            logging.exception("Unexpected Groq error")
            break

    return "Сервис ИИ временно недоступен. Попробуйте позже."
