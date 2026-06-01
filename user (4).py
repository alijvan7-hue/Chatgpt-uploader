from aiogram import Router, F, Bot
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from config import BOT_NAME, STORAGE_CHANNEL_ID
from keyboards.user import user_menu, joined_button, support_keyboard
from utils.force_join import get_missing_channels, force_join_text

router = Router()


@router.message(CommandStart())
async def start(message: Message, bot: Bot, db):
    await db.add_user(message.from_user)

    if await db.is_banned(message.from_user.id):
        await message.answer("🚫 حساب شما مسدود شده است.")
        return

    args = message.text.split(maxsplit=1)
    file_id = None

    if len(args) > 1 and args[1].isdigit():
        file_id = int(args[1])

    missing = await get_missing_channels(bot, db, message.from_user.id)
    if missing:
        await message.answer(
            force_join_text(missing),
            reply_markup=joined_button(file_id),
            disable_web_page_preview=True
        )
        return

    if file_id:
        await send_file_by_id(message, db, file_id)
        return

    await message.answer(
        f"👋 به <b>{BOT_NAME}</b> خوش آمدید.\n\nاز منوی زیر استفاده کنید:",
        reply_markup=user_menu()
    )


async def send_file_by_id(message: Message, db, file_id: int):
    file = await db.get_file(file_id)

    if not file:
        await message.answer("❌ فایل موردنظر یافت نشد.")
        return

    _, _, storage_message_id, file_name, _, _, _, _ = file

    try:
        await message.bot.copy_message(
            chat_id=message.chat.id,
            from_chat_id=STORAGE_CHANNEL_ID,
            message_id=storage_message_id,
            caption=f"📎 فایل شما: <b>{file_name or 'بدون نام'}</b>"
        )
    except TelegramBadRequest:
        await message.answer("❌ ارسال فایل با خطا مواجه شد. لطفاً با پشتیبانی تماس بگیرید.")


@router.callback_query(F.data.startswith("check_join:"))
async def check_join(callback: CallbackQuery, bot: Bot, db):
    raw = callback.data.split(":", 1)[1]
    file_id = int(raw) if raw.isdigit() else None

    missing = await get_missing_channels(bot, db, callback.from_user.id)

    if missing:
        await callback.message.edit_text(
            "❌ ابتدا در تمامی کانال‌های الزامی عضو شوید.\n\n" + force_join_text(missing),
            reply_markup=joined_button(file_id),
            disable_web_page_preview=True
        )
        await callback.answer()
        return

    await callback.message.edit_text("✅ عضویت شما تأیید شد.")

    if file_id:
        await send_file_by_id(callback.message, db, file_id)
    else:
        await callback.message.answer("از منوی زیر استفاده کنید:", reply_markup=user_menu())

    await callback.answer()


@router.callback_query(F.data == "support")
async def support(callback: CallbackQuery):
    await callback.message.edit_text(
        "📞 برای ارتباط با پشتیبانی روی دکمه زیر بزنید:",
        reply_markup=support_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "user_get_file")
async def get_file_help(callback: CallbackQuery):
    await callback.message.edit_text(
        "📥 برای دریافت فایل، باید لینک اختصاصی فایل را باز کنید.\n\n"
        "نمونه:\n"
        "https://t.me/BOT_USERNAME?start=FILE_ID"
    )
    await callback.answer()
