*构建虚拟环境（可选）*
```
python -m venv .venv


# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

# 主要流程
```text
麦克风收音 → 唤醒词检测 → 语音活动检测(VAD) → 语音转文字(STT) → LLM + Agent → 文字转语音(TTS) → 扬声器播放 ┐
                               ↑                                                                     |
                               └─────────────────────────────────────────────────────────────────────┘
```

## 唤醒词检测
### openWakeWord
#### 1.安装依赖
```bash
pip install openwakeword

# Windows 只支持 onnx
pip install onnxruntime

# Linux tflite 和 onnx 都支持，tflite 更好
pip install tflite-runtime
```

#### 2.下载唤醒词模型文件
- 下载地址：https://openwakeword.com/library


## 语音活动检测(VAD)
### 1.安装依赖
```bash
pip install sounddevice numpy
```

### 2.根据具体使用场景，调节可配置参数（可选）
详见 `VADAudioStream#measure_noise()`


## 语音转文字(STT)
### 方案一：FunASR
*中文友好，支持情感识别*
#### 1.安装依赖
```bash
pip install funasr
pip install torch torchaudio
```

#### 2.下载模型文件：
- [SenseVoiceSmall](https://modelscope.cn/models/iic/SenseVoiceSmall)


### 方案二：Vosk
*轻量*
#### 1.安装依赖
```bash
pip install vosk
```

#### 2.下载模型文件：
- [vosk-model-cn-0.22](https://alphacephei.com/vosk/models)


## 大语言模型(LLM)推理
### 方式一：API调用（OpenAI）
#### 安装依赖
```bash
pip install openai
```

### 方式二：本地调用（Llama.cpp 不推荐）
#### 1.下载模型文件
- [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)

#### 2.安装依赖
*安装预编译whl包*
```bash
# CPU版本
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

# GPU版本（需CUDA环境）
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu118
```


## 文字转语音(TTS)
### 方案一：Edge-TTS
*质量高，需联网*
#### 安装依赖
```bash
pip install edge-tts
```


# 附加项
## 进程常驻与开机自启
#### 1.编写启动脚本 `start.sh`
```bash
#!/bin/bash
cd /home/pi/voicebot  # 修改为实际路径
python3 main.py >> /var/log/voicebot.log 2>&1
```
赋予执行权限：`chmod +x start.sh`

#### 2.创建 systemd 服务文件
`/etc/systemd/system/voicebot.service`:
```ini
[Unit]
Description=Voice Assistant Service
After=network.target sound.target

[Service]
Type=simple
User=pi
ExecStart=/home/pi/voicebot/start.sh
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### 3.启动服务
```bash
sudo systemctl enable voicebot.service
sudo systemctl start voicebot.service
```
