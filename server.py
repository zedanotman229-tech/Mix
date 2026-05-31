# server.py — سيرفر FastAPI (الجسر بين البوت ولوحة التحكم)

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import uvicorn
import os

from config import DASHBOARD_API_KEY, HOST, PORT
from database import db

app = FastAPI(title="Mix Bot API")

# تقديم لوحة التحكم كـ static files
app.mount("/static", StaticFiles(directory="static"), name="static")


# ── التحقق من API Key ──────────────────────
def verify_key(x_api_key: str = Header(...)):
    if x_api_key != DASHBOARD_API_KEY:
        raise HTTPException(status_code=401, detail="مفتاح API غير صحيح")
    return True


# ── صفحة لوحة التحكم ──────────────────────
@app.get("/")
def dashboard():
    return FileResponse("static/dashboard.html")


# ── API: الإحصائيات ────────────────────────
@app.get("/api/stats")
def get_stats(auth=Depends(verify_key)):
    stats = db.get_stats()
    folders = db.get_folders()
    return {
        "total_users":    stats.get("total_users", 0),
        "active_folders": stats.get("active_folders", 0),
        "joins_today":    stats.get("joins_today", 0),
        "joins_month":    stats.get("joins_month", 0),
        "weekly":         stats.get("weekly", [0]*7),
        "total_folders":  len(folders),
    }


# ── API: المجلدات ──────────────────────────
@app.get("/api/folders")
def get_folders(auth=Depends(verify_key)):
    return db.get_folders()


class FolderModel(BaseModel):
    id: str
    name: str
    emoji: str
    invite_link: str
    active: bool = True


@app.post("/api/folders")
def create_folder(folder: FolderModel, auth=Depends(verify_key)):
    folders = db.get_folders()
    if any(f["id"] == folder.id for f in folders):
        raise HTTPException(400, "المعرف مستخدم بالفعل")
    db.add_folder(folder.dict())
    db.log_activity("إنشاء مجلد", 0, "Admin", folder.name)
    return {"success": True, "folder": folder.dict()}


@app.put("/api/folders/{folder_id}")
def update_folder(folder_id: str, updates: dict, auth=Depends(verify_key)):
    db.update_folder(folder_id, updates)
    db.log_activity("تعديل مجلد", 0, "Admin", folder_id)
    return {"success": True}


@app.delete("/api/folders/{folder_id}")
def delete_folder(folder_id: str, auth=Depends(verify_key)):
    db.delete_folder(folder_id)
    db.log_activity("حذف مجلد", 0, "Admin", folder_id)
    return {"success": True}


# ── API: الإعدادات ─────────────────────────
@app.get("/api/settings")
def get_settings(auth=Depends(verify_key)):
    return db.get_all_settings()


@app.put("/api/settings")
def update_settings(updates: dict, auth=Depends(verify_key)):
    db.update_settings(updates)
    return {"success": True}


# ── API: السجلات ───────────────────────────
@app.get("/api/logs")
def get_logs(limit: int = 50, auth=Depends(verify_key)):
    return db.get_logs(limit)


# ── API: حالة البوت ────────────────────────
@app.get("/api/status")
def bot_status(auth=Depends(verify_key)):
    active = db.get_setting("bot_active")
    return {"online": active, "bot": "Mix Bot"}


@app.post("/api/toggle")
def toggle_bot(auth=Depends(verify_key)):
    current = db.get_setting("bot_active")
    db.set_setting("bot_active", not current)
    db.log_activity("تغيير حالة البوت", 0, "Admin")
    return {"online": not current}


if __name__ == "__main__":
    uvicorn.run("server:app", host=HOST, port=PORT, reload=True)
