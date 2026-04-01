from aiogram import Dispatcher

from .channel import channel_router
from .user import user_router
from .system import system_router


def register_routers(dp: Dispatcher):
    dp.include_router(user_router)
    dp.include_router(channel_router)
    dp.include_router(system_router)
