"""视频快速阅读MCP - 配置管理"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Literal

from dotenv import load_dotenv

# 加载项目根目录的 .env 文件（仅用于非敏感配置）
load_dotenv(Path(__file__).parent.parent / ".env")


@dataclass
class Config:
    """项目配置"""
    
    # Whisper 配置
    # qwen=优先使用本地Qwen3-ASR服务(失败则回退到local), local=本地Whisper模型, api=OpenAI Whisper API
    whisper_mode: Literal["api", "local", "qwen"] = os.getenv("WHISPER_MODE", "qwen")
    whisper_api_key: str = os.getenv("WHISPER_API_KEY", "")
    whisper_model_size: str = os.getenv("WHISPER_MODEL_SIZE", "base")
    
    # LLM 配置（MiniMax）
    llm_provider: Literal["minimax", "openai"] = os.getenv("LLM_PROVIDER", "minimax")
    minimax_api_key: str = os.getenv("MINIMAX_API_KEY", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.minimaxi.com/anthropic")
    llm_model: str = os.getenv("LLM_MODEL", "MiniMax-M2.7")
    
    # 兼容性别名
    @property
    def llm_api_key(self) -> str:
        return self.minimax_api_key
    
    # 音频提取配置
    temp_dir: Path = field(default_factory=lambda: Path("./temp"))
    output_format: str = "mp3"
    audio_bitrate: str = "128k"
    
    # 工作目录
    project_root: Path = field(default_factory=lambda: Path(__file__).parent.parent)
    
    def __post_init__(self):
        """确保临时目录存在"""
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量创建配置"""
        return cls()
    
    def validate(self) -> list[str]:
        """验证配置，返回错误列表"""
        errors = []
        
        # Whisper API mode requires API key (qwen and local don't)
        if self.whisper_mode == "api" and not self.whisper_api_key:
            errors.append("WHISPER_API_KEY is required when WHISPER_MODE=api")
        
        # LLM always required
        if not self.llm_api_key:
            errors.append("MINIMAX_API_KEY is required")
        
        # Validate LLM base URL format
        if self.llm_base_url and not self.llm_base_url.startswith(("http://", "https://")):
            errors.append("LLM_BASE_URL must start with http:// or https://")
        
        # Validate temp directory is writable
        if self.temp_dir.exists() and not os.access(self.temp_dir, os.W_OK):
            errors.append(f"Temp directory {self.temp_dir} is not writable")
        
        return errors


# 全局默认配置
default_config = Config.from_env()
