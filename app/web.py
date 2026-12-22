import re
import socket
import asyncio
import ipaddress
from urllib.parse import urlparse, urljoin

import httpx
from bs4 import BeautifulSoup

URL_RE = re.compile(r"https?://[^\s<>\"')]+")
MAX_BYTES = 1_000_000  # больше мегабайта не скачиваем
MAX_CHARS = 8000       # сколько текста страницы отдаём модели


def _is_public(host: str) -> bool:
    """Защита: не даём боту ходить во внутреннюю сеть и на localhost."""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


async def fetch_page(url: str):
    """Возвращает (заголовок, текст страницы)."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; TelegramBot)"}
    async with httpx.AsyncClient(timeout=15, follow_redirects=False, headers=headers) as client:
        for _ in range(4):  # не больше 3 перенаправлений
            p = urlparse(url)
            if p.scheme not in ("http", "https") or not p.hostname:
                raise ValueError("некорректный адрес")
            if not await asyncio.to_thread(_is_public, p.hostname):
                raise ValueError("адрес недоступен или запрещён")
            async with client.stream("GET", url) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers["location"])
                    continue
                r.raise_for_status()
                ctype = r.headers.get("content-type", "")
                if "text" not in ctype and "json" not in ctype:
                    raise ValueError(f"тип {ctype or 'неизвестен'} не поддерживается")
                data = b""
                async for chunk in r.aiter_bytes():
                    data += chunk
                    if len(data) > MAX_BYTES:
                        break
                raw = data.decode(r.encoding or "utf-8", errors="replace")
                is_html = "html" in ctype
            break
        else:
            raise ValueError("слишком много перенаправлений")

    title = ""
    if is_html:
        soup = BeautifulSoup(raw, "html.parser")
        title = soup.title.get_text(strip=True) if soup.title else ""
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript", "form", "svg"]):
            tag.decompose()
        text = soup.get_text("\n", strip=True)
    else:
        text = raw
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return title, text[:MAX_CHARS]