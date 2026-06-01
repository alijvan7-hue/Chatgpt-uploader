from aiogram.fsm.state import StatesGroup, State


class AdminStates(StatesGroup):
    waiting_upload_file = State()
    waiting_broadcast = State()
    waiting_search = State()
    waiting_add_admin = State()
    waiting_remove_admin = State()
    waiting_ban_user = State()
    waiting_unban_user = State()
    waiting_user_info = State()
    waiting_add_channel = State()
    waiting_remove_channel = State()
