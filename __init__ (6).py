from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def admin_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 بررسی وضعیت", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📢 پیام همگانی", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📂 مدیریت فایل‌ها", callback_data="admin_files")],
        [InlineKeyboardButton(text="📤 آپلود فایل", callback_data="admin_upload")],
        [InlineKeyboardButton(text="🔍 جستجوی فایل", callback_data="admin_search")],
        [InlineKeyboardButton(text="👥 مدیریت ادمین‌ها", callback_data="admin_admins")],
        [InlineKeyboardButton(text="🚫 مدیریت کاربران", callback_data="admin_users")],
        [InlineKeyboardButton(text="📢 عضویت اجباری", callback_data="admin_force_join")],
        [InlineKeyboardButton(text="💾 دریافت بکاپ", callback_data="admin_backup")],
        [InlineKeyboardButton(text="⚙️ تنظیمات", callback_data="admin_settings")]
    ])


def back_cancel():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin_back"),
            InlineKeyboardButton(text="❌ لغو عملیات", callback_data="admin_cancel")
        ]
    ])


def file_actions(file_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📎 مشاهده لینک", callback_data=f"file_link:{file_id}")],
        [InlineKeyboardButton(text="ℹ️ اطلاعات فایل", callback_data=f"file_info:{file_id}")],
        [InlineKeyboardButton(text="🗑 حذف فایل", callback_data=f"file_delete:{file_id}")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin_files")]
    ])


def files_keyboard(files):
    rows = []
    for file_id, name, size, created_at in files:
        rows.append([InlineKeyboardButton(text=f"📄 {name or 'بدون نام'}", callback_data=f"file_open:{file_id}")])
    rows.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def force_join_menu(enabled: bool):
    status = "✅ فعال" if enabled else "❌ غیرفعال"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"وضعیت: {status}", callback_data="noop")],
        [InlineKeyboardButton(text="➕ افزودن کانال", callback_data="fj_add")],
        [InlineKeyboardButton(text="➖ حذف کانال", callback_data="fj_remove")],
        [InlineKeyboardButton(text="🔄 تغییر وضعیت", callback_data="fj_toggle")],
        [InlineKeyboardButton(text="📋 لیست کانال‌ها", callback_data="fj_list")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin_back")]
    ])


def admins_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ افزودن ادمین", callback_data="admin_add_admin")],
        [InlineKeyboardButton(text="➖ حذف ادمین", callback_data="admin_remove_admin")],
        [InlineKeyboardButton(text="📋 لیست ادمین‌ها", callback_data="admin_list_admins")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin_back")]
    ])


def users_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚫 بن کاربر", callback_data="user_ban")],
        [InlineKeyboardButton(text="✅ آن‌بن کاربر", callback_data="user_unban")],
        [InlineKeyboardButton(text="ℹ️ اطلاعات کاربر", callback_data="user_info")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="admin_back")]
    ])
