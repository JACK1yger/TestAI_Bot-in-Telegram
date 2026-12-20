import re
import html

LIMIT = 3500  # лимит Telegram 4096, берём с запасом


def split_text(text: str, limit: int = LIMIT):
    """Режет ответ на части и не ломает блоки кода: незакрытый блок
    закрывается в конце части и открывается заново в следующей."""
    if text.count("```") % 2 == 1:
        text += "\n```"
    chunks, current, in_code, lang = [], "", False, ""
    for line in text.split("\n"):
        while len(line) > limit:  # очень длинную строку режем принудительно
            head, line = line[:limit], line[limit:]
            current, chunks = _push(current, head, chunks, in_code, lang, limit)
        current, chunks = _push(current, line, chunks, in_code, lang, limit)
        if line.strip().startswith("```"):
            in_code = not in_code
            lang = line.strip()[3:].strip() if in_code else ""
    if current.strip():
        chunks.append(current)
    return chunks or [""]


def _push(current, line, chunks, in_code, lang, limit):
    # длину считаем после экранирования (< > & раздувают текст)
    size = len(html.escape(current, quote=False)) + len(html.escape(line, quote=False)) + 1
    if current and size > limit - 10:
        if in_code and not line.strip().startswith("```"):
            current += "\n```"
        chunks.append(current)
        current = f"```{lang}" if in_code and not line.strip().startswith("```") else ""
    current = f"{current}\n{line}" if current else line
    return current, chunks


def to_html(text: str) -> str:
    """Markdown от модели -> HTML, который понимает Telegram."""
    parts = re.split(r"(```.*?```)", text, flags=re.DOTALL)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            m = re.match(r"```([\w+#.-]*)[ \t]*\n?(.*?)```$", part, flags=re.DOTALL)
            lang, code = (m.group(1), m.group(2)) if m else ("", part.strip("`"))
            code = html.escape(code.strip("\n"), quote=False)
            if lang:
                out.append(f'<pre><code class="language-{html.escape(lang)}">{code}</code></pre>')
            else:
                out.append(f"<pre>{code}</pre>")
        else:
            part = html.escape(part, quote=False)
            part = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", part)
            part = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", part)
            out.append(part)
    return "".join(out)