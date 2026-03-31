from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from apps.botapp.models import Movie
from bot.bot import bot
from .common import (
    is_admin,
    get_reply_forward_info,
    build_preview_caption,
    _db_sync,
)

user_router = Router(name="user-router")


@user_router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(f"Hello, {message.from_user.full_name}!\nWelcome to the bot (webhook edition).")


@user_router.message(Command("help"))
async def cmd_help(message: Message):
    text = [
        "Commands:",
        "/start - Start the bot",
        "/help - This help message",
        "/kino <code> - Preview movie as user (admin only)",
        "/caption <text> - Set caption (reply to forwarded movie)",
        "/title <text> - Set title (reply to forwarded movie)",
        "/code <new_code> - Change code (reply to forwarded movie)",
    ]
    await message.answer("\n".join(text))


@user_router.message(Command("caption"))
async def cmd_caption(message: Message):
    if not is_admin(message.from_user.id if message.from_user else None):
        return
    info = get_reply_forward_info(message)
    if not info:
        await message.answer("Reply qilingan forwarded movie topilmadi.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Caption matnini yuboring: /caption Yangi matn")
        return
    channel_id, message_id = info
    caption = parts[1].strip()
    updated = await _db_sync(Movie.objects.filter(channel_id=channel_id, message_id=message_id).update)(
        caption=caption
    )
    if updated:
        await message.answer("Caption yangilandi.")
    else:
        await message.answer("Movie topilmadi.")


@user_router.message(Command("title"))
async def cmd_title(message: Message):
    if not is_admin(message.from_user.id if message.from_user else None):
        return
    info = get_reply_forward_info(message)
    if not info:
        await message.answer("Reply qilingan forwarded movie topilmadi.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Title matnini yuboring: /title Yangi nom")
        return
    channel_id, message_id = info
    title = parts[1].strip()
    updated = await _db_sync(Movie.objects.filter(channel_id=channel_id, message_id=message_id).update)(
        title=title
    )
    if updated:
        await message.answer("Title yangilandi.")
    else:
        await message.answer("Movie topilmadi.")


@user_router.message(Command("code"))
async def cmd_code(message: Message):
    if not is_admin(message.from_user.id if message.from_user else None):
        return
    info = get_reply_forward_info(message)
    if not info:
        await message.answer("Reply qilingan forwarded movie topilmadi.")
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer("Yangi kodni yuboring: /code 1234")
        return
    channel_id, message_id = info
    new_code = int(parts[1].strip())
    exists = await _db_sync(Movie.objects.filter(code=new_code).exists)()
    if exists:
        await message.answer("Bu kod allaqachon mavjud.")
        return
    updated = await _db_sync(Movie.objects.filter(channel_id=channel_id, message_id=message_id).update)(
        code=new_code
    )
    if updated:
        await message.answer("Kod yangilandi.")
    else:
        await message.answer("Movie topilmadi.")


@user_router.message(Command("kino"))
async def cmd_kino(message: Message):
    if not is_admin(message.from_user.id if message.from_user else None):
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip().isdigit():
        await message.answer("ERROR: /kino <code> raqam bo'lishi kerak.")
        return
    code = int(parts[1].strip())
    movie = await _db_sync(Movie.objects.filter(code=code, is_active=True).first)()
    if not movie:
        await message.answer(f"ERROR: {code} kodi topilmadi.")
        return
    preview_caption = build_preview_caption(movie.title, movie.caption)
    await bot.copy_message(
        chat_id=message.chat.id,
        from_chat_id=movie.channel_id,
        message_id=movie.message_id,
        caption=preview_caption if preview_caption else None,
        parse_mode="HTML",
        request_timeout=5,
    )


@user_router.message(F.text)
async def echo(message: Message):
    await message.answer(message.text)
