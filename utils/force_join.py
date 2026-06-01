from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError


async def get_missing_channels(bot: Bot, db, user_id: int) -> list:
    if not await db.force_join_enabled():
        return []

    channels = await db.list_channels()
    missing = []

    for cid, channel_id, username, title, invite_link in channels:
        try:
            member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
            if member.status in ("left", "kicked", "banned"):
                missing.append((title or username, invite_link or f"https://t.me/{username.replace('@', '')}"))
        except (TelegramBadRequest, TelegramForbiddenError):
            pass

    return missing


def force_join_text(missing: list) -> str:
    text = "⚠️ برای استفاده از ربات، ابتدا در کانال‌های زیر عضو شوید:\n\n"
    for title, link in missing:
        text += f"👉 [{title}]({link})\n"
    text += "\nبعد از عضویت، دکمه «عضو شدم» را بزنید."
    return text
