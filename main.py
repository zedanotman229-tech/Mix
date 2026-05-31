# main.py — تشغيل البوت والسيرفر معاً

import asyncio
import threading
import uvicorn
from bot import dp, bot
from server import app
from config import HOST, PORT


def run_server():
    """تشغيل FastAPI في thread منفصل"""
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


async def run_bot():
    """تشغيل البوت"""
    print("🤖 Mix Bot يعمل...")
    print(f"🌐 لوحة التحكم: http://localhost:{PORT}")
    await dp.start_polling(bot)


if __name__ == "__main__":
    # تشغيل السيرفر في الخلفية
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()

    # تشغيل البوت
    asyncio.run(run_bot())
