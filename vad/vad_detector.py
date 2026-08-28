#!/usr/bin/env python3

import sounddevice as sd
import numpy as np
from collections import deque
import logging

logger = logging.getLogger(__name__)

class VADDetector:
    """
    基于能量阈值的语音活动检测器 (VAD)
    使用 sounddevice 实时流读取音频，检测说话开始和结束， 返回完整的语音段落 (float32 数组)。
    """
    def __init__(self, 
                 samplerate=16000,          # 采样率
                 frame_duration=25,         # 每帧时长（毫秒）
                 start_threshold=0.02,      # 开始说话的能量阈值 (RMS)，高于此值判定为开始说话。安静环境建议 0.01~0.03，嘈杂环境可能需要提高（0.05~0.1）
                 end_threshold=0.01,        # 结束说话的能量阈值 (RMS)
                 silence_duration=1.0,      # 停止后需持续静音多少秒才认为结束
                 pre_speech_padding=0.1,    # 保留说话开始前的音频（秒）
                 max_duration=30            # 最大录音时长（秒）
    ):
        self.samplerate = samplerate
        self.start_threshold = start_threshold
        self.end_threshold = end_threshold
        self.silence_duration = silence_duration
        self.pre_speech_padding = pre_speech_padding
        self.frame_size = int(samplerate * frame_duration / 1000)                   # 每帧采样数
        self.pre_frames = int(pre_speech_padding * samplerate / self.frame_size)    # 预缓冲帧数
        self.max_frames = int(max_duration * samplerate / self.frame_size)          # 最大帧数

    def _rms(self, frame):
        """计算帧的均方根能量"""
        return np.sqrt(np.mean(frame ** 2))

    def listen(self) -> np.ndarray:
        """
        阻塞直到检测到完整语音段落，返回 np.float32 数组。
        """
        audio_buffer = []                           # 收集全部音频（用于返回）
        pre_buffer = deque(maxlen=self.pre_frames)  # 环形缓冲区，保留说话前的少量音频
        state = "SILENCE"
        silence_frames = 0
        frame_count = 0
        
        with sd.InputStream(
            samplerate=self.samplerate,
            channels=1,
            dtype='float32',
            blocksize=self.frame_size,
        ) as stream:
            while frame_count < self.max_frames:
                frame, overflowed = stream.read(self.frame_size)
                if overflowed:
                    continue
                frame = frame.flatten()
                energy = self._rms(frame)

                if state == "SILENCE":
                    pre_buffer.append(frame)
                    if energy > self.start_threshold:
                        logger.info("检测到语音开始")
                        state = "SPEAKING"
                        # 将预缓冲的音频加入正式缓冲
                        audio_buffer.extend(pre_buffer)
                        silence_frames = 0
                else:  # SPEAKING
                    audio_buffer.append(frame)
                    if energy < self.end_threshold:
                        silence_frames += 1
                        if silence_frames * self.frame_size / self.samplerate >= self.silence_duration:
                            # 切除末尾静音
                            del audio_buffer[-silence_frames:]
                            logger.info("语音结束")
                            break
                    else:
                        silence_frames = 0  # 重新出现声音，重置静音计数

                frame_count += 1

        if frame_count >= self.max_frames and state == "SPEAKING":
            # TODO 可以执行一个回调函数，给个提示音
            logger.warning("警告：达到最大录音时长，语音可能不完整")

        if state == "SILENCE":
            return np.array([], dtype=np.float32)

        # 将所有帧合并为一个数组
        return np.concatenate(audio_buffer)


def measure_noise(dur=3):
    """根据输出设置 start_threshold 为环境RMS的2~3倍，end_threshold 设为环境RMS的1.5倍左右"""
    device_info = sd.query_devices(None, "input")
    samplerate = int(device_info["default_samplerate"])
    rec = sd.rec(int(dur*samplerate), samplerate=samplerate, channels=1, dtype='float32')
    sd.wait()
    print("环境 RMS:", np.sqrt(np.mean(rec**2)))
