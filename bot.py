"""
Mix Folder Bot — بوت المجلد
يستخدم aiogram 3.x + FastAPI للوحة التحكم
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.filters import CommandStart, Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
from config import BOT_TOKEN, ADMIN_IDS, FOLDERS
from database import db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())


# ──────────────────────────────────────────
# بناء لوحة الأزرار الرئيسية
# ──────────────────────────────────────────
def build_main_keyboard() -> InlineKeyboardMarkup:
    """
    أزرار رمادية مع إيموجي تيليغرام مميز لكل مجلد
    كل زر يفتح رابط المجلد مباشرة
    """
    buttons = []
    for folder in db.get_folders():
        if folder["active"]:
            btn = InlineKeyboardButton(
                text=f"{folder['emoji']}  {folder['name']}",
                url=folder["invite_link"]
            )
            buttons.append([btn])

    # زر إضافي: عدد المجلدات والمساعدة
    buttons.append([
        InlineKeyboardButton(text="📊  إحصائيات", callback_data="stats"),
        InlineKeyboardButton(text="❓  مساعدة", callback_data="help")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def build_admin_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📁  إدارة المجلدات", callback_data="admin_folders")],
        [InlineKeyboardButton(text="📊  الإحصائيات",     callback_data="admin_stats")],
        [InlineKeyboardButton(text="💬  تعديل الرسالة",  callback_data="admin_msg")],
        [InlineKeyboardButton(text="🔄  إعادة تشغيل",    callback_data="admin_restart")],
    ])


# ──────────────────────────────────────────
# /start
# ──────────────────────────────────────────
@dp.message(CommandStart())
async def cmd_start(message: Message):
    user = message.from_user
    db.log_activity("start", user.id, user.username or "")
    db.increment_stat("total_users")

    welcome = db.get_setting("welcome_message") or (
        "👋 <b>أهلاً بك في بوت Mix!</b>\n\n"
        "اختر أحد المجلدات أدناه للانضمام دفعة واحدة\n"
        "لجميع المجموعات والقنوات المرتبطة بـ:\n\n"
        "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄\n"
        "اضغط على الزر الذي يناسبك 👇"
    )

    await message.answer(
        welcome,
        reply_markup=build_main_keyboard()
    )


# ──────────────────────────────────────────
# /admin
# ──────────────────────────────────────────
@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ ليس لديك صلاحية.")
        return
    await message.answer(
        "🔧 <b>لوحة الأدمن</b>\n\nاستخدم لوحة التحكم الويب للإدارة الكاملة:",
        reply_markup=build_admin_keyboard()
    )


# ──────────────────────────────────────────
# Callbacks
# ──────────────────────────────────────────
@dp.callback_query(F.data == "stats")
async def cb_stats(call: CallbackQuery):
    stats = db.get_stats()
    text = (
        "📊 <b>إحصائيات Mix Bot</b>\n\n"
        f"👤 إجمالي المستخدمين: <b>{stats['total_users']}</b>\n"
        f"📁 المجلدات النشطة: <b>{stats['active_folders']}</b>\n"
        f"🔗 الانضمامات اليوم: <b>{stats['joins_today']}</b>\n"
        f"📅 الانضمامات هذا الشهر: <b>{stats['joins_month']}</b>\n"
    )
    await call.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 رجوع", callback_data="back_main")]
        ])
    )
    await call.answer()


@dp.callback_query(F.data == "help")
async def cb_help(call: CallbackQuery):
    await call.message.edit_text(
        "❓ <b>كيف يعمل البوت؟</b>\n\n"
        "• اضغط على أي مجلد\n"
        "• سيفتح تيليغرام ويعرض المجموعات والقنوات\n"
        "• اضغط <b>إضافة المجلد</b> للانضمام دفعة واحدة ✅\n\n"
        "الانضمام <b>طوعي تماماً</b> ويمكنك المغادرة في أي وقت.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 رجوع", callback_data="back_main")]
        ])
    )
    await call.answer()


@dp.callback_query(F.data == "back_main")
async def cb_back(call: CallbackQuery):
    welcome = db.get_setting("welcome_message") or "👇 اختر المجلد:"
    await call.message.edit_text(welcome, reply_markup=build_main_keyboard())
    await call.answer()


@dp.callback_query(F.data == "admin_stats")
async def cb_admin_stats(call: CallbackQuery):
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("⛔", show_alert=True); return
    stats = db.get_stats()
    await call.message.edit_text(
        f"📊 <b>إحصائيات تفصيلية</b>\n\n"
        f"👤 المستخدمون: {stats['total_users']}\n"
        f"📁 المجلدات: {stats['active_folders']}\n"
        f"🔗 الانضمامات اليوم: {stats['joins_today']}\n"
        f"🌐 لوحة التحكم: http://localhost:8000",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙", callback_data="back_admin")]
        ])
    )
    await call.answer()


@dp.callback_query(F.data == "back_admin")
async def cb_back_admin(call: CallbackQuery):
    if call.from_user.id not in ADMIN_IDS:
        await call.answer("⛔"); return
    await call.message.edit_text(
        "🔧 <b>لوحة الأدمن</b>",
        reply_markup=build_admin_keyboard()
    )
    await call.answer()


# ──────────────────────────────────────────
# تشغيل البوت
# ──────────────────────────────────────────
async def main():
    logger.info("🚀 Mix Bot starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
