import os
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext

from config import DB_PATH, STORAGE_CHANNEL_ID
from keyboards.admin import (
    admin_menu,
    back_cancel,
    files_keyboard,
    file_actions,
    force_join_menu,
    admins_menu,
    users_menu
)
from states.admin_states import AdminStates
from utils.helpers import format_size, extract_file_info

router = Router()


async def ensure_admin(event, db) -> bool:
    user_id = event.from_user.id
    return await db.is_admin(user_id)


# ─── پنل اصلی ────────────────────────────────────────────────────────────────

@router.message(Command("admin"))
async def admin_start(message: Message, db):
    if not await ensure_admin(message, db):
        return
    await message.answer("👑 پنل مدیریت ربات:", reply_markup=admin_menu())


@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.clear()
    await callback.message.edit_text("👑 پنل مدیریت ربات:", reply_markup=admin_menu())
    await callback.answer()


@router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.clear()
    await callback.message.edit_text("❌ عملیات لغو شد.", reply_markup=admin_menu())
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery):
    await callback.answer()


# ─── آمار ────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_stats")
async def stats(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return

    s = await db.stats()
    text = (
        "📊 <b>وضعیت ربات</b>\n\n"
        f"👤 تعداد کاربران: <b>{s['users']}</b>\n"
        f"📁 تعداد فایل‌ها: <b>{s['files']}</b>\n"
        f"👑 تعداد ادمین‌ها: <b>{s['admins']}</b>\n"
        f"🚫 کاربران بن‌شده: <b>{s['banned']}</b>\n"
        f"📢 عضویت اجباری: <b>{'فعال ✅' if s['force_join_enabled'] else 'غیرفعال ❌'}</b>"
    )
    await callback.message.edit_text(text, reply_markup=admin_menu())
    await callback.answer()


# ─── آپلود فایل ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_upload")
async def upload_file(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return

    await state.set_state(AdminStates.waiting_upload_file)
    await callback.message.edit_text(
        "📤 فایل موردنظر را ارسال کنید.\n\n"
        "فایل روی سرور ذخیره نمی‌شود و فقط داخل کانال Storage کپی خواهد شد.",
        reply_markup=back_cancel()
    )
    await callback.answer()


@router.message(AdminStates.waiting_upload_file)
async def receive_file(message: Message, bot: Bot, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return

    file_unique_id, file_name, file_size = extract_file_info(message)
    if not file_unique_id:
        await message.answer("❌ فقط فایل، عکس، ویدیو، صوت یا ویس ارسال کنید.", reply_markup=back_cancel())
        return

    copied = await bot.copy_message(
        chat_id=STORAGE_CHANNEL_ID,
        from_chat_id=message.chat.id,
        message_id=message.message_id
    )

    temp_link = "pending"
    file_db_id = await db.add_file(
        file_unique_id=file_unique_id,
        storage_message_id=copied.message_id,
        file_name=file_name,
        file_size=file_size or 0,
        uploader_id=message.from_user.id,
        link=temp_link
    )

    bot_info = await bot.get_me()
    final_link = f"https://t.me/{bot_info.username}?start={file_db_id}"
    await db.update_file_link(file_db_id, final_link)

    await state.clear()

    await message.answer(
        "✅ فایل با موفقیت ثبت شد.\n\n"
        f"📄 نام فایل: <b>{file_name}</b>\n"
        f"📦 حجم: <b>{format_size(file_size)}</b>\n"
        f"🔗 لینک اختصاصی:\n{final_link}",
        reply_markup=admin_menu()
    )


# ─── مدیریت فایل‌ها ──────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_files")
async def list_files(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return

    files = await db.list_files()
    if not files:
        await callback.message.edit_text("📂 هنوز فایلی ثبت نشده است.", reply_markup=admin_menu())
    else:
        await callback.message.edit_text("📂 فایل‌های ثبت‌شده:", reply_markup=files_keyboard(files))
    await callback.answer()


@router.callback_query(F.data.startswith("file_open:"))
async def open_file(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return

    file_id = int(callback.data.split(":")[1])
    file = await db.get_file(file_id)

    if not file:
        await callback.message.edit_text("❌ فایل یافت نشد.", reply_markup=admin_menu())
        return

    _, _, _, file_name, file_size, created_at, _, _ = file
    await callback.message.edit_text(
        f"📄 <b>{file_name}</b>\n"
        f"📦 حجم: {format_size(file_size)}\n"
        f"📅 تاریخ ثبت: {created_at}",
        reply_markup=file_actions(file_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("file_link:"))
async def file_link(callback: CallbackQuery, db):
    file_id = int(callback.data.split(":")[1])
    file = await db.get_file(file_id)
    if not file:
        await callback.answer("فایل یافت نشد.", show_alert=True)
        return
    await callback.message.edit_text(f"📎 لینک فایل:\n{file[7]}", reply_markup=file_actions(file_id))
    await callback.answer()


@router.callback_query(F.data.startswith("file_info:"))
async def file_info(callback: CallbackQuery, db):
    file_id = int(callback.data.split(":")[1])
    file = await db.get_file(file_id)

    if not file:
        await callback.answer("فایل یافت نشد.", show_alert=True)
        return

    fid, unique_id, msg_id, name, size, created, uploader, link = file
    await callback.message.edit_text(
        "ℹ️ <b>اطلاعات فایل</b>\n\n"
        f"🆔 شناسه: <code>{fid}</code>\n"
        f"🔑 Unique ID: <code>{unique_id}</code>\n"
        f"📨 Message ID: <code>{msg_id}</code>\n"
        f"📄 نام: {name}\n"
        f"📦 حجم: {format_size(size)}\n"
        f"👤 آپلودکننده: <code>{uploader}</code>\n"
        f"📅 تاریخ: {created}\n"
        f"🔗 لینک: {link}",
        reply_markup=file_actions(file_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("file_delete:"))
async def file_delete(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    file_id = int(callback.data.split(":")[1])
    await db.delete_file(file_id)
    await callback.message.edit_text("🗑 فایل از دیتابیس حذف شد.", reply_markup=admin_menu())
    await callback.answer()


# ─── جستجو ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_search")
async def search_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return

    await state.set_state(AdminStates.waiting_search)
    await callback.message.edit_text("🔍 نام فایل یا شناسه فایل را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_search)
async def search_result(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return

    rows = await db.search_files(message.text.strip())
    await state.clear()

    if not rows:
        await message.answer("❌ نتیجه‌ای یافت نشد.", reply_markup=admin_menu())
        return

    text = "🔍 <b>نتایج جستجو:</b>\n\n"
    for fid, name, size, created in rows:
        text += f"🆔 {fid} | 📄 {name} | 📦 {format_size(size)}\n"

    await message.answer(text, reply_markup=admin_menu())


# ─── ارسال همگانی ────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_broadcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return

    await state.set_state(AdminStates.waiting_broadcast)
    await callback.message.edit_text("📢 پیام همگانی را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_broadcast)
async def broadcast_send(message: Message, bot: Bot, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return

    users = await db.all_users()
    success = 0
    failed = 0

    for (user_id,) in users:
        try:
            await bot.copy_message(user_id, message.chat.id, message.message_id)
            success += 1
        except Exception:
            failed += 1

    await state.clear()
    await message.answer(
        "📢 ارسال همگانی پایان یافت.\n\n"
        f"✅ موفق: <b>{success}</b>\n"
        f"❌ ناموفق: <b>{failed}</b>",
        reply_markup=admin_menu()
    )


# ─── مدیریت ادمین‌ها ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_admins")
async def admin_manage(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    await callback.message.edit_text("👥 مدیریت ادمین‌ها:", reply_markup=admins_menu())
    await callback.answer()


@router.callback_query(F.data == "admin_add_admin")
async def add_admin_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_add_admin)
    await callback.message.edit_text("➕ آیدی عددی ادمین جدید را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_add_admin)
async def add_admin_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return
    if not message.text.isdigit():
        await message.answer("❌ آیدی عددی معتبر ارسال کنید.")
        return

    await db.add_admin(int(message.text))
    await state.clear()
    await message.answer("✅ ادمین اضافه شد.", reply_markup=admin_menu())


@router.callback_query(F.data == "admin_remove_admin")
async def remove_admin_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_remove_admin)
    await callback.message.edit_text("➖ آیدی عددی ادمین را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_remove_admin)
async def remove_admin_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return
    if not message.text.isdigit():
        await message.answer("❌ آیدی عددی معتبر ارسال کنید.")
        return

    await db.remove_admin(int(message.text))
    await state.clear()
    await message.answer("✅ ادمین حذف شد.", reply_markup=admin_menu())


@router.callback_query(F.data == "admin_list_admins")
async def list_admins(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    rows = await db.list_admins()
    text = "📋 <b>لیست ادمین‌ها:</b>\n\n"
    for user_id, username, added_at in rows:
        text += f"👤 <code>{user_id}</code> | {username or '-'}\n"
    await callback.message.edit_text(text, reply_markup=admins_menu())
    await callback.answer()


# ─── مدیریت کاربران ──────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_users")
async def users_manage(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    await callback.message.edit_text("🚫 مدیریت کاربران:", reply_markup=users_menu())
    await callback.answer()


@router.callback_query(F.data == "user_ban")
async def ban_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_ban_user)
    await callback.message.edit_text("🚫 آیدی عددی کاربر را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_ban_user)
async def ban_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return
    if message.text.isdigit():
        await db.ban_user(int(message.text))
        await state.clear()
        await message.answer("🚫 کاربر بن شد.", reply_markup=admin_menu())
    else:
        await message.answer("❌ آیدی عددی معتبر ارسال کنید.")


@router.callback_query(F.data == "user_unban")
async def unban_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_unban_user)
    await callback.message.edit_text("✅ آیدی عددی کاربر را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_unban_user)
async def unban_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return
    if message.text.isdigit():
        await db.unban_user(int(message.text))
        await state.clear()
        await message.answer("✅ کاربر آن‌بن شد.", reply_markup=admin_menu())
    else:
        await message.answer("❌ آیدی عددی معتبر ارسال کنید.")


@router.callback_query(F.data == "user_info")
async def user_info_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_user_info)
    await callback.message.edit_text("ℹ️ آیدی عددی کاربر را ارسال کنید:", reply_markup=back_cancel())
    await callback.answer()


@router.message(AdminStates.waiting_user_info)
async def user_info_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return
    if not message.text.isdigit():
        await message.answer("❌ آیدی عددی معتبر ارسال کنید.")
        return

    user = await db.get_user(int(message.text))
    await state.clear()

    if not user:
        await message.answer("❌ کاربر یافت نشد.", reply_markup=admin_menu())
        return

    uid, username, full_name, is_banned, created_at = user
    await message.answer(
        "ℹ️ <b>اطلاعات کاربر</b>\n\n"
        f"🆔 آیدی: <code>{uid}</code>\n"
        f"👤 نام: {full_name or '-'}\n"
        f"📛 یوزرنیم: @{username or '-'}\n"
        f"🚫 بن: {'بله' if is_banned else 'خیر'}\n"
        f"📅 تاریخ عضویت: {created_at}",
        reply_markup=admin_menu()
    )


# ─── عضویت اجباری ────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_force_join")
async def force_join_panel(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    enabled = await db.force_join_enabled()
    await callback.message.edit_text("📢 مدیریت عضویت اجباری:", reply_markup=force_join_menu(enabled))
    await callback.answer()


@router.callback_query(F.data == "fj_toggle")
async def fj_toggle(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    current = await db.force_join_enabled()
    await db.set_force_join(not current)
    enabled = await db.force_join_enabled()
    status = "فعال ✅" if enabled else "غیرفعال ❌"
    await callback.message.edit_text(
        f"🔄 وضعیت عضویت اجباری: <b>{status}</b>",
        reply_markup=force_join_menu(enabled)
    )
    await callback.answer()


@router.callback_query(F.data == "fj_list")
async def fj_list(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    channels = await db.list_channels()
    if not channels:
        await callback.answer("هیچ کانالی ثبت نشده.", show_alert=True)
        return

    text = "📋 <b>کانال‌های عضویت اجباری:</b>\n\n"
    for cid, channel_id, username, title, invite_link in channels:
        text += f"🆔 DB:{cid} | {title or username} | <code>{channel_id}</code>\n"

    enabled = await db.force_join_enabled()
    await callback.message.edit_text(text, reply_markup=force_join_menu(enabled))
    await callback.answer()


@router.callback_query(F.data == "fj_add")
async def fj_add_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_add_channel)
    await callback.message.edit_text(
        "➕ اطلاعات کانال را در قالب زیر ارسال کنید:\n\n"
        "<code>CHANNEL_ID | @username | عنوان | لینک دعوت</code>\n\n"
        "مثال:\n"
        "<code>-1001234567890 | @mychannel | کانال من | https://t.me/mychannel</code>",
        reply_markup=back_cancel()
    )
    await callback.answer()


@router.message(AdminStates.waiting_add_channel)
async def fj_add_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return

    parts = [p.strip() for p in message.text.split("|")]
    if len(parts) < 4 or not parts[0].lstrip("-").isdigit():
        await message.answer(
            "❌ فرمت نادرست. لطفاً به این شکل ارسال کنید:\n"
            "<code>CHANNEL_ID | @username | عنوان | لینک دعوت</code>",
            reply_markup=back_cancel()
        )
        return

    channel_id, username, title, invite_link = int(parts[0]), parts[1], parts[2], parts[3]
    await db.add_channel(channel_id, username, title, invite_link)
    await state.clear()
    await message.answer("✅ کانال اضافه شد.", reply_markup=admin_menu())


@router.callback_query(F.data == "fj_remove")
async def fj_remove_start(callback: CallbackQuery, state: FSMContext, db):
    if not await ensure_admin(callback, db):
        return
    await state.set_state(AdminStates.waiting_remove_channel)
    await callback.message.edit_text(
        "➖ شناسه DB کانال را ارسال کنید (از لیست کانال‌ها قابل مشاهده است):",
        reply_markup=back_cancel()
    )
    await callback.answer()


@router.message(AdminStates.waiting_remove_channel)
async def fj_remove_done(message: Message, state: FSMContext, db):
    if not await db.is_admin(message.from_user.id):
        return
    if not message.text.isdigit():
        await message.answer("❌ شناسه عددی معتبر ارسال کنید.")
        return

    await db.remove_channel(int(message.text))
    await state.clear()
    await message.answer("✅ کانال حذف شد.", reply_markup=admin_menu())


# ─── بکاپ ────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_backup")
async def send_backup(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return

    if not os.path.exists(DB_PATH):
        await callback.answer("فایل دیتابیس یافت نشد.", show_alert=True)
        return

    doc = FSInputFile(DB_PATH, filename="backup.sqlite3")
    await callback.message.answer_document(doc, caption="💾 بکاپ دیتابیس")
    await callback.answer()


# ─── تنظیمات ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_settings")
async def settings_panel(callback: CallbackQuery, db):
    if not await ensure_admin(callback, db):
        return
    enabled = await db.force_join_enabled()
    text = (
        "⚙️ <b>تنظیمات ربات</b>\n\n"
        f"📢 عضویت اجباری: <b>{'فعال ✅' if enabled else 'غیرفعال ❌'}</b>\n\n"
        "برای تغییر تنظیمات عضویت اجباری از منوی «عضویت اجباری» استفاده کنید."
    )
    await callback.message.edit_text(text, reply_markup=admin_menu())
    await callback.answer()
