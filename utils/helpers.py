from aiogram.types import Message


def format_size(size: int) -> str:
    if not size:
        return "نامشخص"
    if size < 1024:
        return f"{size} B"
    elif size < 1024 ** 2:
        return f"{size / 1024:.1f} KB"
    elif size < 1024 ** 3:
        return f"{size / 1024 ** 2:.1f} MB"
    else:
        return f"{size / 1024 ** 3:.1f} GB"


def extract_file_info(message: Message):
    if message.document:
        return message.document.file_unique_id, message.document.file_name, message.document.file_size
    elif message.video:
        return message.video.file_unique_id, message.video.file_name or "video.mp4", message.video.file_size
    elif message.audio:
        return message.audio.file_unique_id, message.audio.file_name or "audio.mp3", message.audio.file_size
    elif message.photo:
        photo = message.photo[-1]
        return photo.file_unique_id, "photo.jpg", photo.file_size
    elif message.voice:
        return message.voice.file_unique_id, "voice.ogg", message.voice.file_size
    elif message.video_note:
        return message.video_note.file_unique_id, "video_note.mp4", message.video_note.file_size
    return None, None, None
