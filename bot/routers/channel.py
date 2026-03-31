from aiogram import Router
from aiogram.types import Message

from apps.botapp.models import Movie
from .common import (
    ALLOWED_CHANNEL_ID,
    extract_code,
    strip_code,
    get_reply_channel_info,
    fire_and_forget,
    send_channel_message,
    _db_sync,
)

channel_router = Router(name="channel-router")


@channel_router.channel_post()
async def handle_channel_post(message: Message):
    # Accept only a configured channel if provided
    if ALLOWED_CHANNEL_ID and message.chat and message.chat.id != ALLOWED_CHANNEL_ID:
        return

    # Handle channel commands (/caption, /title, /code) by replying to a post
    if message.text and message.text.startswith("/"):
        cmd, *rest = message.text.split(maxsplit=1)
        payload = rest[0].strip() if rest else ""
        info = get_reply_channel_info(message)
        if not info:
            fire_and_forget(send_channel_message(message, "ERROR: reply topilmadi. Movie postga reply qiling."))
            return
        channel_id, message_id = info
        if cmd == "/caption":
            if not payload:
                fire_and_forget(send_channel_message(message, "ERROR: caption matni yo'q."))
                return
            await _db_sync(Movie.objects.filter(channel_id=channel_id, message_id=message_id).update)(
                caption=payload
            )
            fire_and_forget(send_channel_message(message, f"OK: caption yangilandi. msg_id={message_id}"))
            return
        if cmd == "/title":
            if not payload:
                fire_and_forget(send_channel_message(message, "ERROR: title matni yo'q."))
                return
            await _db_sync(Movie.objects.filter(channel_id=channel_id, message_id=message_id).update)(
                title=payload
            )
            fire_and_forget(send_channel_message(message, f"OK: title yangilandi. msg_id={message_id}"))
            return
        if cmd == "/code":
            if not payload.isdigit():
                fire_and_forget(send_channel_message(message, "ERROR: yangi kod raqam bo'lishi kerak."))
                return
            new_code = int(payload)
            exists = await _db_sync(Movie.objects.filter(code=new_code).exists)()
            if exists:
                fire_and_forget(send_channel_message(message, f"ERROR: {new_code} kodi allaqachon mavjud."))
                return
            await _db_sync(Movie.objects.filter(channel_id=channel_id, message_id=message_id).update)(
                code=new_code
            )
            fire_and_forget(send_channel_message(message, f"OK: kod yangilandi -> {new_code}. msg_id={message_id}"))
            return

    # Save only videos
    if not message.video:
        fire_and_forget(send_channel_message(message, "ERROR: faqat video qabul qilinadi."))
        return

    raw_caption = message.caption or ""
    code = extract_code(raw_caption)
    if not code:
        fire_and_forget(send_channel_message(message, "ERROR: kod topilmadi (captionda 1234 bo'lishi kerak)."))
        return

    caption = strip_code(raw_caption, code)

    await _db_sync(Movie.objects.update_or_create)(
        code=code,
        defaults={
            "caption": caption,
            "channel_id": message.chat.id,
            "message_id": message.message_id,
        },
    )
    fire_and_forget(send_channel_message(message, f"OK: saqlandi. code={code} msg_id={message.message_id}"))
