# AGENTS.md

## Project Shape
- Python voice assistant pipeline: wake word -> VAD -> STT -> LLM/Agent tools -> TTS, wired in `main.py`.
- There is no `requirements.txt`, `pyproject.toml`, test config, lint config, or CI; dependency commands in `README.md` are the only checked-in setup source.
- `models/` and `.env` are gitignored but required for local runs; avoid deleting or assuming model files are reproducible from the repo.

## Run And Setup
- Create/activate venv with `python -m venv .venv`; on Windows use `.venv\Scripts\activate`, on Unix use `source .venv/bin/activate`.
- Run the full assistant with `python main.py`; this requires microphone/speaker access, local model files, network for Edge TTS/weather, and LLM env vars.
- Required `.env` keys for the OpenAI-compatible client are `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`.
- Main expects `models/pico.tflite` for wake word and `models/SenseVoiceSmall` for FunASR STT.
- Focused sanity checks available as scripts: `python agent/agent.py` for LLM/tool loop and `python tts/tts_edge.py` for Edge TTS playback.

## Dependency Notes
- Runtime imports used by current code include `python-dotenv`, `sounddevice`, `numpy`, `openwakeword`, `funasr`, `torch`, `torchaudio`, `openai`, `edge-tts`, `soundfile`, and `requests`.
- Vosk STT is present in `stt/stt_vosk.py`, but the active `STT` export is FunASR via `stt/__init__.py`.
- Wake word framework is inferred from the model extension in `wakeword/openWakeWord.py`; `main.py` currently passes a `.tflite` model.

## Code Wiring Gotchas
- Package imports mix relative and bare imports: e.g. `agent/agent.py` imports `prompt`, and tool modules import `tool`. Check import paths when changing execution style or moving files.
- Agent tools use the `@tool` decorator in `agent/tools/tool.py`; tool schemas are built from registered functions and docstrings, so import order matters if adding tools.
- VAD thresholds are environment-dependent; `vad/vad_detector.py` has `measure_noise()` for calibration before changing defaults.

## Deployment Files
- `start.sh` and `voicebot.service` are Raspberry Pi/systemd examples with hard-coded `/home/pi/voicebot`; update paths/users before installing them.
