#!/usr/bin/env python3
# -*- encoding: utf-8 -*-

import edge_tts
import asyncio
import tempfile
import os
import sounddevice as sd
import soundfile as sf

class TTSEngine:
    def __init__(self, voice="zh-CN-XiaoxiaoNeural"):
        self.voice = voice

    async def _generate(self, text, output_path):
        """异步生成音频文件"""
        communicate = edge_tts.Communicate(text, self.voice)
        await communicate.save(output_path)

    def speak(self, text):
        """同步接口：将文本转为音频并直接播放"""
        if not text:
            return
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp_path = f.name

        try:
            # 运行异步任务
            asyncio.run(self._generate(text, tmp_path))
            # 读取音频文件并播放
            data, sr = sf.read(tmp_path, dtype='float32')
            sd.play(data, samplerate=sr)
            sd.wait()
        finally:
            os.unlink(tmp_path)



if __name__ == "__main__":
    tts = TTSEngine()
    tts.speak("斐波那契数列，又称黄金分割数列，指的是这样一个数列：1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144……。这个数列的每个数字都是由前两个数字相加而得到的，所以数列的第一两个数字都是1。这个数列在自然界中有很多应用，比如在植物、动物、动物行为、人体、宇宙结构等很多方面都可以看到斐波那契数列的身影。")