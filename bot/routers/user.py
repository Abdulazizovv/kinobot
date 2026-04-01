from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from apps.botapp.models import Movie, TgUser, RequiredChannel, UserInteraction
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
    await _register_user(message)
    payload = _get_start_payload(message)
    await _log_interaction(message, kind="start", text=message.text or "", payload=payload or "")

    if not await _check_required_channels(message):
        return

    if payload and payload.isdigit():
        await _send_movie_by_code(message, int(payload))
        return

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
    await _send_movie_by_code(message, code, preview=True)


@user_router.message(F.text)
async def handle_text(message: Message):
    await _register_user(message)
    await _log_interaction(message, kind="text", text=message.text or "", payload="")
    if not await _check_required_channels(message):
        return
    text = (message.text or "").strip()
    if text.isdigit():
        await _db_sync(TgUser.objects.filter(tg_id=message.from_user.id).update)(last_code=text)
        await _send_movie_by_code(message, int(text))
        return


@user_router.callback_query(F.data == "check_subs")
async def cb_check_subs(callback: CallbackQuery):
    if not callback.message:
        return
    await _log_interaction(callback.message, kind="check_subs", text="", payload="")
    if not await _check_required_channels(callback.message):
        await callback.answer("Hali hammasi obuna emas.")
        return
    await callback.answer("Tasdiqlandi.")
    await callback.message.delete()

    # Continue with pending start payload or last_code
    payload = await _db_sync(TgUser.objects.filter(tg_id=callback.from_user.id).values_list("start_payload", flat=True).first)()
    last_code = await _db_sync(TgUser.objects.filter(tg_id=callback.from_user.id).values_list("last_code", flat=True).first)()
    if payload and str(payload).isdigit():
        await _send_movie_by_code(callback.message, int(payload))
        return
    if last_code and str(last_code).isdigit():
        await _send_movie_by_code(callback.message, int(last_code))
        return
    await callback.message.answer("Rahmat! Endi kino kodini yuboring.")


async def _register_user(message: Message) -> None:
    if not message.from_user:
        return
    u = message.from_user
    full_name = " ".join([x for x in [u.first_name, u.last_name] if x])
    payload = _get_start_payload(message)
    await _db_sync(TgUser.objects.update_or_create)(
        tg_id=u.id,
        defaults={
            "username": u.username or "",
            "first_name": u.first_name or "",
            "last_name": u.last_name or "",
            "full_name": full_name,
            "start_payload": payload or "",
            "is_active": True,
        },
    )


def _get_start_payload(message: Message) -> str | None:
    text = (message.text or "").strip()
    if not text.startswith("/start"):
        return None
    parts = text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else None


async def _check_required_channels(message: Message) -> bool:
    if not message.from_user:
        return True
    channels = await _db_sync(list)(RequiredChannel.objects.filter(is_active=True))
    if not channels:
        return True
    not_joined = []
    for ch in channels:
        try:
            member = await bot.get_chat_member(ch.chat_id, message.from_user.id)
            if member.status in ("left", "kicked"):
                not_joined.append(ch)
        except Exception:
            not_joined.append(ch)
    if not not_joined:
        return True

    kb = InlineKeyboardBuilder()
    for ch in not_joined:
        if ch.invite_link:
            url = ch.invite_link
        elif ch.username:
            url = f"https://t.me/{ch.username.lstrip('@')}"
        else:
            url = ""
        if url:
            kb.button(text=ch.title or ch.username or str(ch.chat_id), url=url)
    kb.adjust(1)
    await message.answer(
        "Iltimos, quyidagi kanallarga obuna bo'ling va qayta urinib ko'ring:",
        reply_markup=kb.as_markup() if kb.buttons else None,
    )
    # Add check button
    kb_check = InlineKeyboardBuilder()
    kb_check.button(text="✅ Tekshirish", callback_data="check_subs")
    await message.answer("Obuna bo'lgach, tekshirishni bosing.", reply_markup=kb_check.as_markup())
    return False


async def _send_movie_by_code(message: Message, code: int, preview: bool = False) -> None:
    movie = await _db_sync(Movie.objects.filter(code=code, is_active=True).first)()
    if not movie:
        await message.answer(f"{code} kodi bo'yicha kino topilmadi.")
        return
    caption = build_preview_caption(movie.title, movie.caption)
    await bot.copy_message(
        chat_id=message.chat.id,
        from_chat_id=movie.channel_id,
        message_id=movie.message_id,
        caption=caption if caption else None,
        parse_mode="HTML",
        request_timeout=10,
    )


async def _log_interaction(message: Message, kind: str, text: str, payload: str) -> None:
    if not message.from_user:
        return
    await _db_sync(UserInteraction.objects.create)(
        tg_user_id=message.from_user.id,
        chat_id=message.chat.id if message.chat else 0,
        kind=kind,
        text=text[:2000],
        payload=payload[:255],
    )
