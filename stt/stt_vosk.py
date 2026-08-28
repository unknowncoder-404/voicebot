#!/usr/bin/env python3
# -*- encoding: utf-8 -*-

import json
import numpy as np
from vosk import Model, KaldiRecognizer

class STT:
    """
    语音转文本 (STT)
    """
    def __init__(self, model_path: str, samplerate=16000):
        model = Model(model_path)
        self.rec = KaldiRecognizer(model, samplerate)

    def transcribe(self, audio_data) -> str:
        if len(audio_data) == 0:
            return ""

        # 重置识别器状态
        self.rec.Reset()

        # 转换为 16-bit PCM 字节串（Vosk 默认要求）
        audio_data = self._to_int16_bytes(audio_data)

        # 喂入整段音频
        self.rec.AcceptWaveform(audio_data)

        # 获取最终识别结果
        res = json.loads(self.rec.FinalResult())
        text = res.get("text", "")
        return text


    def _to_int16_bytes(self, audio_data):
        """
        将多种音频格式统一转换为 Vosk 所需的 int16 字节串。
        支持：
        - numpy.ndarray (float32/float64/int16/...)
        - bytes (直接返回)
        """
        if isinstance(audio_data, np.ndarray):
            if np.issubdtype(audio_data.dtype, np.floating):
                # 将浮点类型归一化到 [-1, 1] 并转换为 int16。float32 幅值范围通常为 [-1, 1]
                # audio_data = np.clip(audio_data, -1.0, 1.0)
                audio_data = (audio_data * 32767).astype(np.int16)
            else:
                # 已经是整数类型，直接转为 int16
                audio_data = audio_data.astype(np.int16)
            return audio_data.tobytes()
        elif isinstance(audio_data, bytes):
            return audio_data
        else:
            raise TypeError("Unsupported audio data type. Expected numpy.ndarray or bytes.")
