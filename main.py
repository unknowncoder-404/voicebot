#!/usr/bin/env python3

from wakeword import WakeWordDetector
from vad import VADDetector
from stt import STT
from agent import LLM, Agent
from tts import TTSEngine

import os
import time
import logging
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

logging.basicConfig(
    # filename='voicebot.log',
    level=logging.WARNING,
    format='%(asctime)s %(levelname)s - %(name)s : %(message)s'
)

logger = logging.getLogger(__name__)

model_dir = os.path.join(os.path.dirname(__file__), "models")

# 主循环
def main():
    wakeword = WakeWordDetector(os.path.join(model_dir, "pico.tflite"))

    vad = VADDetector(max_duration=30)

    stt = STT(os.path.join(model_dir, "SenseVoiceSmall"))

    agent = Agent(LLM(api_key=os.getenv("LLM_API_KEY"), base_url=os.getenv("LLM_BASE_URL"), model=os.getenv("LLM_MODEL")))

    tts = TTSEngine()

    try:
        while True:
            # 1. 等待唤醒词
            if not wakeword.wait_for_wakeword():
                continue
            logger.info(f"检测到唤醒词 '{wakeword.mdl_name}'")

            # 2. TODO 提示用户说话（可选播放提示音）

            # VAD
            audio = vad.listen()
            if len(audio) == 0:
                break  # 跳出内层循环，重新等待唤醒词
            logger.info(f"捕捉到 {len(audio)/vad.samplerate:.2f} 秒语音")

            # STT
            user_text = stt.transcribe(audio)
            if not user_text:
                continue
            logger.info(f"STT识别: {user_text}")

            # LLM + Agent
            assistant_text = ""
            for text in agent.run(user_text):
                assistant_text += text
            logger.info(f"LLM结果:{assistant_text}")

            # TTS
            tts.speak(assistant_text)
            logger.info("TTS播放结束")

            # 短暂停顿，避免本句结尾被下一轮 VAD 捕获
            time.sleep(0.3)

    except KeyboardInterrupt:
        return
    except Exception as e:
        logger.error(f"Error occurred: {e}")

if __name__ == "__main__":
    main()