"""AI分析模块 - 使用LLM对内容进行正反两面分析"""

import os
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class LLMAnalyzer:
    """LLM分析器,支持MiniMax和OpenAI API"""

    SYSTEM_PROMPT = """你是一个专业的视频内容分析师。你的任务是分析视频转写内容,提供:
1. 核心内容摘要
2. 主要观点和论据
3. 正面评价(价值、亮点)
4. 反面评价(问题、局限)
5. 适合人群

请用结构化的JSON格式输出分析结果。"""

    ANALYSIS_TEMPLATE = """请分析以下视频转写内容:

{content}

请提供JSON格式的分析结果,包含以下字段:
- summary: 核心内容摘要(100字以内)
- main_points: 主要观点列表
- pros: 正面评价列表
- cons: 反面评价列表
- target_audience: 适合人群
- key_takeaways: 关键要点列表

请确保输出是有效的JSON格式。"""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.minimax.chat/v1",
        model: str = "MiniMax-Text-01",
        provider: str = "minimax"
    ):
        """
        初始化LLM分析器

        Args:
            api_key: API密钥
            base_url: API基础URL
            model: 模型名称
            provider: "minimax" 或 "openai"
        """
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.provider = provider

    def analyze(self, text: str, max_chars: int = 50000) -> dict:
        """
        分析文本内容

        Args:
            text: 待分析的文本(视频转写内容)
            max_chars: 最大处理字符数

        Returns:
            分析结果字典
        """
        if not text or not text.strip():
            raise ValueError("Empty text provided for analysis")

        # 截断过长的文本
        if len(text) > max_chars:
            logger.warning(f"Text too long ({len(text)} chars), truncating to {max_chars}")
            text = text[:max_chars]

        logger.info(f"Analyzing text ({len(text)} chars) with {self.provider}")

        if self.provider == "minimax":
            return self._analyze_minimax(text)
        else:
            return self._analyze_openai(text)

    def _analyze_minimax(self, text: str) -> dict:
        """使用MiniMax API分析"""
        try:
            import openai
        except ImportError:
            raise RuntimeError("openai package not installed. Run: pip install openai")

        client = openai.OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

        # MiniMax不支持response_format参数,需要移除
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": self.ANALYSIS_TEMPLATE.format(content=text)}
            ],
            temperature=0.7
        )

        content = response.choices[0].message.content
        logger.info("Analysis complete")
        
        import json
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse failed: {e}. Attempting recovery...")
            return self._recover_json(content)
    
    def _analyze_openai(self, text: str) -> dict:
        """使用OpenAI API分析"""
        try:
            import openai
        except ImportError:
            raise RuntimeError("openai package not installed. Run: pip install openai")

        client = openai.OpenAI(api_key=self.api_key)

        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": self.ANALYSIS_TEMPLATE.format(content=text)}
            ],
            response_format={"type": "json_object"},
            temperature=0.7
        )

        content = response.choices[0].message.content
        logger.info("Analysis complete")
        
        import json
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse failed: {e}. Attempting recovery...")
            return self._recover_json(content)
    
    def _recover_json(self, content: str) -> dict:
        """从可能包含Markdown代码块的文本中恢复JSON"""
        import json
        import re
        
        # Try direct parse first
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass
        
        # Try to extract JSON from markdown code block
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", content, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON object bounds
        for start in range(len(content)):
            if content[start] == '{':
                for end in range(len(content), start, -1):
                    if content[end - 1] == '}':
                        try:
                            result = json.loads(content[start:end])
                            logger.info(f"Recovered JSON by bounds: {start}-{end}")
                            return result
                        except json.JSONDecodeError:
                            continue
        
        # Last resort: return a minimal valid structure
        logger.error("All JSON recovery attempts failed, returning minimal structure")
        return {
            "summary": content[:500] if content else "解析失败",
            "main_points": [],
            "pros": [],
            "cons": [],
            "target_audience": "未知",
            "key_takeaways": ["内容解析失败，请检查原始输出"]
        }
    
    def analyze_with_raw_output(self, text: str) -> str:
        """
        分析文本,返回原始LLM输出(不含JSON解析)

        Args:
            text: 待分析的文本

        Returns:
            原始LLM输出
        """
        if not text or not text.strip():
            raise ValueError("Empty text provided for analysis")

        if len(text) > 50000:
            text = text[:50000]

        logger.info(f"Analyzing text with raw output ({len(text)} chars)")

        try:
            import openai
        except ImportError:
            raise RuntimeError("openai package not installed")

        if self.provider == "minimax":
            client = openai.OpenAI(api_key=self.api_key, base_url=self.base_url)
        else:
            client = openai.OpenAI(api_key=self.api_key)

        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": self.ANALYSIS_TEMPLATE.format(content=text)}
            ],
            temperature=0.7
        )

        return response.choices[0].message.content
