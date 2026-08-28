#!/usr/bin/env python3

import json
from datetime import datetime
from pathlib import Path

from .tool import tool


_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
_REMINDERS_FILE = _DATA_DIR / "reminders.json"


def _load_reminders() -> list[dict]:
    if not _REMINDERS_FILE.exists():
        return []
    with _REMINDERS_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("提醒数据格式错误")
    return data


def _save_reminders(reminders: list[dict]) -> None:
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _REMINDERS_FILE.open("w", encoding="utf-8") as f:
        json.dump(reminders, f, ensure_ascii=False, indent=2)


@tool
def add_reminder(content: str, remind_at: str = "") -> str:
    """保存一条提醒事项。

    Args:
        content: 提醒内容，例如 明天早上带伞。
        remind_at: 可选的提醒时间文本，建议使用用户原话或 ISO 时间，例如 2026-07-13 18:30。
    """
    content = content.strip()
    if not content:
        raise ValueError("提醒内容不能为空")

    reminders = _load_reminders()
    next_id = max((item.get("id", 0) for item in reminders), default=0) + 1
    reminder = {
        "id": next_id,
        "content": content,
        "remind_at": remind_at.strip(),
        "done": False,
        "created_at": datetime.now().astimezone().isoformat(),
    }
    reminders.append(reminder)
    _save_reminders(reminders)
    return json.dumps(reminder, ensure_ascii=False)


@tool
def list_reminders(include_done: bool = False) -> str:
    """列出已保存的提醒事项。

    Args:
        include_done: 是否包含已经完成的提醒事项。
    """
    reminders = _load_reminders()
    if not include_done:
        reminders = [item for item in reminders if not item.get("done", False)]
    return json.dumps(reminders, ensure_ascii=False)


@tool
def complete_reminder(reminder_id: int) -> str:
    """将指定提醒事项标记为完成。

    Args:
        reminder_id: 提醒事项的编号，可先通过 list_reminders 查询。
    """
    reminders = _load_reminders()
    for reminder in reminders:
        if reminder.get("id") == reminder_id:
            reminder["done"] = True
            reminder["completed_at"] = datetime.now().astimezone().isoformat()
            _save_reminders(reminders)
            return json.dumps(reminder, ensure_ascii=False)
    raise ValueError(f"未找到提醒事项：{reminder_id}")
