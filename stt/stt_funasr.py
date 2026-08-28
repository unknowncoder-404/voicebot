#!/usr/bin/env python3

import json
import re

from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess


TAG_PATTERN = re.compile(r"<\|([^|]+)\|>")

EMOTIONS = {"HAPPY", "SAD", "ANGRY", "NEUTRAL", "FEARFUL", "DISGUSTED", "SURPRISED"}
EVENTS = {"Speech", "Applause", "Laughter", "Cry", "Cough", "Sneeze", "Breath", "Music", "Noise"}


class STT:
    def __init__(self, model_path: str, device="cpu"):
        self.model = AutoModel(
            model=model_path,
            device=device,
            disable_update=True
        )

    def transcribe(self, audio_data) -> str:
        """
        {"emotion":"NEUTRAL","event":"Speech","text":"..."}
        """
        if len(audio_data) == 0:
            return ""

        res = self.model.generate(audio_data)
        if not res:
            return ""

        raw_text = (res[0].get("text") or "").strip()
        if not raw_text:
            return ""

        return json.dumps(self._parse_sensevoice(raw_text), ensure_ascii=False)
    
    def _parse_sensevoice(self, raw_text: str) -> dict[str, str]:
        tags = TAG_PATTERN.findall(raw_text)

        text = rich_transcription_postprocess(raw_text).strip()
        emotion, event = ''

        for tag in tags:
            if tag in EMOTIONS:
                emotion = tag
            elif tag in EVENTS:
                event = tag

        return {
            "emotion": emotion,
            "event": event,
            "text": text,
        }
