#!/bin/bash
cd /home/pi/voicebot  # 修改为实际路径
python3 main.py >> /var/log/voicebot.log 2>&1