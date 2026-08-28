#!/usr/bin/env python3

from typing import Generator
import json
from . import LLM
from .tools import TOOLS, execute_tool
from . import prompt

class Agent:
    def __init__(self, llm_client: LLM, max_steps: int = 10) -> None:
        self.llm_client = llm_client
        self.max_steps = max_steps  # 最大步数
    
    def run(self, user_query: str) -> Generator[str, None, None]:
        """
        执行 ReAct 循环，生成事件：
        {"type": "text", "content": "..."}          实时思考文本
        {"type": "tool_call", "name": ..., "arguments": {...}}  工具调用
        {"type": "tool_result", "content": "..."}    工具返回结果
        """
        messages = [
            {"role": "system", "content": prompt.get_system_prompt()},
            {"role": "user", "content": user_query},
        ]
        current_step = 0

        while current_step < self.max_steps:
            current_step += 1
            
            for event in self.llm_client.chat_stream(messages, tools=TOOLS):
                match event["type"]:
                    case "text":
                        yield event["content"]

                    case "finish":
                        if event["reason"] == "tool_calls":
                            # 收集工具调用信息，构建助手消息
                            tool_calls = event["tool_calls"]
                            messages.append({
                                "role": "assistant",
                                "content": event["content"],  # 可能为空
                                "tool_calls": tool_calls
                            })

                            for tc in tool_calls:
                                func_name = tc["function"]["name"]
                                arguments = json.loads(tc["function"]["arguments"])
                                result = execute_tool(func_name, arguments)

                                # 工具结果消息
                                messages.append({
                                    "role": "tool",
                                    "tool_call_id": tc["id"],
                                    "content": result,
                                })

                            # 工具执行完毕，跳出当前 LLM 事件循环，进入下一轮 ReAct
                            break

                        else:
                            # 模型给出最终答案，保存到历史并结束（这里没有区分是自然结束，还是非自然结束）
                            messages.append({
                                "role": "assistant",
                                "content": event["content"]
                            })
                            return

                    case _:
                        raise ValueError("Invalid type")

        # 超过最大步数
        raise InterruptedError("已达最大步数，请求中断")



if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    # 加载 .env 文件
    load_dotenv()
    
    llm = LLM(api_key=os.getenv("LLM_API_KEY"), base_url=os.getenv("LLM_BASE_URL"), model=os.getenv("LLM_MODEL"))
    agent = Agent(llm_client=llm)
    
    for text in agent.run("三百三十五除以二十五等于多少"):
        print(text, end="", flush=True)
