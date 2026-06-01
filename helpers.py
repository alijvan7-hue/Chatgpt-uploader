from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def user_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📥 دریافت فایل", callback_data="user_get_file"),
            InlineKeyboardButton(text="📞 تماس با پشتیبانی", callback_data="support")
        ]
    ])


def joined_button(file_id: int | None = None):
    data = f"check_join:{file_id}" if file_id else "check_join:none"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ عضو شدم", callback_data=data)]
    ])


def support_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 ارتباط با پشتیبانی", url="https://t.me/silktoch")]
    ])
