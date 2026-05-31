# database.py — قاعدة البيانات (JSON file)

import json
import os
from datetime import datetime, date
from config import FOLDERS

DB_FILE = "data.json"

DEFAULT_DATA = {
    "folders": FOLDERS,
    "stats": {
        "total_users": 0,
        "joins_today": 0,
        "joins_month": 0,
        "active_folders": len(FOLDERS),
        "weekly": [0, 0, 0, 0, 0, 0, 0]
    },
    "settings": {
        "welcome_message": (
            "👋 <b>أهلاً بك في بوت Mix!</b>\n\n"
            "اختر أحد المجلدات أدناه للانضمام دفعة واحدة\n"
            "لجميع المجموعات والقنوات المرتبطة:\n\n"
            "┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄\n"
            "اضغط على الزر الذي يناسبك 👇"
        ),
        "bot_active": True,
        "notify_admin": True,
        "last_reset_date": str(date.today())
    },
    "activity_log": [],
    "users": []
}


class Database:
    def __init__(self):
        if not os.path.exists(DB_FILE):
            self._write(DEFAULT_DATA)

    def _read(self) -> dict:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: dict):
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── المجلدات ──────────────────────────
    def get_folders(self) -> list:
        return self._read()["folders"]

    def add_folder(self, folder: dict):
        data = self._read()
        data["folders"].append(folder)
        data["stats"]["active_folders"] = sum(1 for f in data["folders"] if f["active"])
        self._write(data)

    def update_folder(self, folder_id: str, updates: dict):
        data = self._read()
        for f in data["folders"]:
            if f["id"] == folder_id:
                f.update(updates)
                break
        data["stats"]["active_folders"] = sum(1 for f in data["folders"] if f["active"])
        self._write(data)

    def delete_folder(self, folder_id: str):
        data = self._read()
        data["folders"] = [f for f in data["folders"] if f["id"] != folder_id]
        data["stats"]["active_folders"] = sum(1 for f in data["folders"] if f["active"])
        self._write(data)

    # ── الإحصائيات ────────────────────────
    def get_stats(self) -> dict:
        data = self._read()
        stats = data["stats"]
        # إعادة تعيين العداد اليومي إذا تغير اليوم
        today = str(date.today())
        if data["settings"].get("last_reset_date") != today:
            stats["joins_today"] = 0
            data["settings"]["last_reset_date"] = today
            self._write(data)
        return stats

    def increment_stat(self, key: str, amount: int = 1):
        data = self._read()
        if key in data["stats"]:
            data["stats"][key] = data["stats"].get(key, 0) + amount
        # تحديث الرسم البياني الأسبوعي
        if key in ("total_users", "joins_today"):
            day_index = date.today().weekday()
            data["stats"]["weekly"][day_index] = data["stats"]["weekly"][day_index] + 1
        self._write(data)

    def update_weekly(self, day: int, val: int):
        data = self._read()
        data["stats"]["weekly"][day] = val
        self._write(data)

    # ── الإعدادات ─────────────────────────
    def get_setting(self, key: str):
        return self._read()["settings"].get(key)

    def set_setting(self, key: str, value):
        data = self._read()
        data["settings"][key] = value
        self._write(data)

    def get_all_settings(self) -> dict:
        return self._read()["settings"]

    def update_settings(self, updates: dict):
        data = self._read()
        data["settings"].update(updates)
        self._write(data)

    # ── السجلات ───────────────────────────
    def log_activity(self, event: str, user_id: int, username: str, folder: str = ""):
        data = self._read()
        entry = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "event": event,
            "user_id": user_id,
            "username": username,
            "folder": folder,
            "status": "نجح"
        }
        data["activity_log"].insert(0, entry)
        data["activity_log"] = data["activity_log"][:200]  # احتفظ بآخر 200 سجل
        self._write(data)

    def get_logs(self, limit: int = 50) -> list:
        return self._read()["activity_log"][:limit]

    # ── المستخدمون ────────────────────────
    def add_user(self, user_id: int, username: str):
        data = self._read()
        ids = [u["id"] for u in data["users"]]
        if user_id not in ids:
            data["users"].append({
                "id": user_id,
                "username": username,
                "joined": str(date.today())
            })
            data["stats"]["total_users"] = len(data["users"])
            self._write(data)
            return True  # مستخدم جديد
        return False  # موجود مسبقاً


db = Database()
