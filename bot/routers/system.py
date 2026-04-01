from aiogram import Router
from aiogram.types import ChatMemberUpdated

from apps.botapp.models import BotChat
from .common import _db_sync

system_router = Router(name="system-router")


@system_router.my_chat_member()
async def handle_my_chat_member(event: ChatMemberUpdated):
    chat = event.chat
    new = event.new_chat_member
    status = new.status
    is_active = status not in ("left", "kicked")
    is_admin = status in ("administrator", "creator")
    can_post = getattr(new, "can_post_messages", False) if is_admin else False
    await _db_sync(BotChat.objects.update_or_create)(
        chat_id=chat.id,
        defaults={
            "type": chat.type or "",
            "title": chat.title or "",
            "username": chat.username or "",
            "is_active": is_active,
            "is_admin": is_admin,
            "can_post": bool(can_post),
        },
    )
