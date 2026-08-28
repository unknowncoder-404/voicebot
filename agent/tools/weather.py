#!/usr/bin/env python3

import json

import requests

from .tool import tool


@tool
def get_weather(location: str = ""):
    """获取指定城市或地点的当前天气信息。

    Args:
        location: 城市名或地点名，例如 Beijing、Xi'an、Singapore。如果省略该值，将根据 IP 地址获得当前位置的报告。
    """
    url = f"https://wttr.in/{location}?format=j2"
    response = requests.get(url, timeout=10)
    if response.ok:
        data = response.json()
        current = data["current_condition"][0]
        return json.dumps({
            "weatherDesc": current["weatherDesc"][0]["value"],
            "temp_C": current["temp_C"],
            "FeelsLikeC": current["FeelsLikeC"],
            "humidity": current["humidity"],
            "observation_time": current["observation_time"]
        })
    raise requests.HTTPError("location not found")
