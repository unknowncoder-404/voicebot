#!/usr/bin/env python3

from openai import OpenAI
from typing import List, Dict, Any, Generator

class LLM:
    def __init__(
        self,
        api_key,
        base_url,
        model,
        temperature=0.7,
        max_tokens=1024,
        timeout=30,
        max_retries=2,
    ):
        if not api_key:
            raise ValueError("api_key is required")
        if not base_url:
            raise ValueError("base_url is required")
        if not model:
            raise ValueError("model is required")

        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
        )
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def chat_stream(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]] | None = None
    ) -> Generator[Dict[str, Any], None, None]:
        """
        发起流式请求，产出统一的事件：
        {"type": "text", "content": "片段"}         # 实时文本增量
        {"type": "finish", "reason": "stop", "content": "完整文本"}
        {"type": "finish", "reason": "tool_calls", "content": "文本", "tool_calls": [...]}
        """
        kwargs: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
        }
        if tools:
            kwargs["tools"] = tools

        full_content = ""
        tool_calls_dict: Dict[int, Dict[str, Any]] = {}
        tool_id_to_index: Dict[str, int] = {}

        stream = self.client.chat.completions.create(**kwargs)

        for chunk in stream:
            if not chunk.choices:
                continue

            choice = chunk.choices[0]
            delta = choice.delta
            finish_reason = choice.finish_reason

            # ---- 文本增量 ----
            if delta and delta.content:
                full_content += delta.content
                yield {"type": "text", "content": delta.content}

            # ---- 工具调用增量（只收集，不产出片段） ----
            if delta and delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx is None:
                        if tc.id and tc.id in tool_id_to_index:
                            idx = tool_id_to_index[tc.id]
                        elif tc.id:
                            idx = len(tool_calls_dict)
                            tool_id_to_index[tc.id] = idx
                        else:
                            idx = 0

                    if idx not in tool_calls_dict:
                        tool_calls_dict[idx] = {
                            "id": "",
                            "function": {"name": "", "arguments": ""},
                        }

                    if tc.id:
                        tool_calls_dict[idx]["id"] = tc.id
                        tool_id_to_index[tc.id] = idx
                    if tc.function:
                        if tc.function.name:
                            tool_calls_dict[idx]["function"]["name"] += tc.function.name
                        if tc.function.arguments:
                            tool_calls_dict[idx]["function"]["arguments"] += tc.function.arguments

            # ---- 流结束，产出最终事件 ----
            if finish_reason:
                event = {
                    "type": "finish",
                    "reason": finish_reason,
                    "content": full_content,
                }

                if finish_reason == "tool_calls":
                    event["tool_calls"] = [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["function"]["name"],
                                "arguments": tc["function"]["arguments"],
                            },
                        }
                        # for _, tc in sorted(tool_calls_dict.items(), key=lambda item: item[0])
                        for tc in tool_calls_dict.values()
                    ]

                yield event
                return

        raise InterruptedError("chunk missing finish_reason")
