#!/usr/bin/env python3

import json
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .tool import tool


@tool
def get_current_time() -> str:
    """获取当前系统时间"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
