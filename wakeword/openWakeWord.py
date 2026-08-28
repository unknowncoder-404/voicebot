#!/usr/bin/env python3

import sounddevice as sd
from openwakeword.model import Model
import time
import os
import logging

logger = logging.getLogger(__name__)

# Windows 环境初次运行时，需要执行以下代码 [issues](https://github.com/dscripka/openWakeWord/issues/187)
# import openwakeword.utils
# openwakeword.utils.download_models()

class WakeWordDetector:
    def __init__(self, model_path:str, threshold=0.5, debounce_time=0.8, device=None):
        """
        model_path: 模型文件路径（.tflite 或 .onnx）
        threshold: 唤醒词检测阈值（0~1，越高越不容易误唤醒）
        debounce_time: 秒，同一唤醒词两次触发的最短间隔
        device: 音频输入设备索引
        """
        framework = os.path.splitext(model_path)[1][1:]
        self.model = Model(
            wakeword_models=[model_path], 
            vad_threshold=0.1,              # 内置 VAD 阈值
            inference_framework=framework
        )
        self.mdl_name = list(self.model.models.keys())[0]   # 唤醒词
        self.threshold = threshold
        self.debounce_time = debounce_time
        self.sample_rate = 16000
        self.chunk_size = 1280  # 80ms 帧（根据 openwakeword 推荐）
        self.device = device

    def wait_for_wakeword(self, max_wait=None) -> bool:
        """
        阻塞等待唤醒词被检测到。

        Args:
            max_wait: 最大等待秒数，None 表示无限等待。

        Returns:
            True: 检测到唤醒词
            False: 超时或出错
        """
        start_time = time.monotonic()

        overflow_count = 0
        reset_threshold = 3   # 连续溢出 3 次触发重置

        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype='int16',
            blocksize=self.chunk_size,
            device=self.device
        ) as stream:
            while True:
                # 超时检查
                if max_wait is not None and (time.monotonic() - start_time) >= max_wait:
                    logger.warning("等待唤醒词超时")
                    return False
                
                audio_data, overflowed = stream.read(self.chunk_size)
                if overflowed:
                    overflow_count += 1
                    logger.warning(f"音频溢出 (连续 {overflow_count} 次)")
                    if overflow_count >= reset_threshold:
                        logger.warning("多次溢出，重置唤醒词模型状态")
                        self.model.reset()
                        overflow_count = 0
                else:
                    overflow_count = 0  # 正常读取，计数归零

                # 进行唤醒词推理
                prediction = self.model.predict(audio_data.flatten(), debounce_time=self.debounce_time, threshold={"pico": self.threshold})
                score = prediction[self.mdl_name]
                if score > self.threshold: # type: ignore
                    return True
