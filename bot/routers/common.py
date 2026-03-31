import asyncio
import logging
import re

from asgiref.sync import sync_to_async
from environs import Env

env = Env()
env.read_env()

ALLOWED_CHANNEL_ID = env.int("ALLOWED_CHANNEL_ID", default=0)
ADMIN_IDS = {int(x) for x in env.list("ADMIN_IDS", default=[]) if str(x).strip()}

_CODE_RE = re.compile(r"\b(\d{3,8})\b")

logger = logging.getLogger("bot.channel")


def _db_sync(func):
    return sync_to_async(func, thread_sensitive=False)


def extract_code(text: str) -> int | None:
    text = (text or "").strip()
    if not text:
        return None
    if text.isdigit():
        return int(text)
    match = _CODE_RE.search(text)
    if match:
        return int(match.group(1))
    return None


def strip_code(text: str, code: int | None) -> str:
    if not text:
        return ""
    if not code:
        return text.strip()
    s = text.strip()
    code_str = str(code)
    if s.startswith(code_str):
        s = s[len(code_str):].lstrip(" -–:\n\t")
    return s.strip()


def build_preview_caption(title: str, caption: str) -> str:
    title = (title or "").strip()
    caption = (caption or "").strip()
    if title and caption:
        return f"<b>{title}</b>\n{caption}"
    if title:
        return f"<b>{title}</b>"
    return caption


def is_admin(user_id: int | None) -> bool:
    if not ADMIN_IDS:
        return True
    return bool(user_id and user_id in ADMIN_IDS)


def get_reply_forward_info(message) -> tuple[int, int] | None:
    reply = message.reply_to_message
    if not reply:
        return None
    if reply.forward_from_chat and reply.forward_from_message_id:
        return (reply.forward_from_chat.id, reply.forward_from_message_id)
    return None


def get_reply_channel_info(message) -> tuple[int, int] | None:
    reply = message.reply_to_message
    if not reply or not message.chat:
        return None
    return (message.chat.id, reply.message_id)


def fire_and_forget(coro) -> None:
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    loop.create_task(coro)


async def _try_reply_channel(message, text: str) -> bool:
    try:
        await message.reply(text, request_timeout=20)
        return True
    except Exception:
        logger.exception("Failed to reply in channel")
        return False


async def send_channel_message(message, text: str) -> None:
    # Reply only (as requested)
    for attempt in range(1, 3):
        if await _try_reply_channel(message, text):
            return
        await asyncio.sleep(0.5 * attempt)
