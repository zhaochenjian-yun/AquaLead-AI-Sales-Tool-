#语言模型调用封装

from openai import OpenAI
import os
from langchain_core.runnables import Runnable
from typing import Any
from dotenv import load_dotenv
load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com/v1"
)

class DeepSeekLLM(Runnable):
    def invoke(self, input: Any, config: dict = None, **kwargs) -> str:
        if isinstance(input, dict):
            prompt = input.get("input") or input.get("question") or str(input)
        else:
            prompt = str(input)

        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content

llm = DeepSeekLLM()
