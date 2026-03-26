"""语音转写模块 - 使用Whisper或Qwen3-ASR进行语音识别"""

import os
import tempfile
import subprocess
from pathlib import Path
from typing import Optional
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# Qwen3-ASR 服务地址（默认本地部署）
QWEN_ASR_BASE_URL = os.getenv("QWEN_ASR_BASE_URL", "http://localhost:8002")


class WhisperClient:
    """语音识别客户端，支持API、本地Whisper、Qwen3-ASR三种模式"""

    def __init__(
        self,
        mode: str = "api",
        api_key: Optional[str] = None,
        model_size: str = "base",
        language: str = "auto"
    ):
        """
        初始化语音识别客户端

        Args:
            mode: "api"=OpenAI Whisper API, "local"=本地Whisper模型, "qwen"=Qwen3-ASR服务(默认)
            api_key: Whisper API密钥（API模式必需）
            model_size: 本地模型大小（base, small, medium, large），仅local模式生效
            language: 语音语言，auto为自动检测
        """
        self.mode = mode
        self.api_key = api_key or os.getenv("WHISPER_API_KEY", "")
        self.model_size = model_size
        self.language = language
    
    def transcribe(self, audio_path: str) -> str:
        """
        语音转文字

        Args:
            audio_path: 音频文件路径

        Returns:
            转写文本
        """
        if not Path(audio_path).exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        if self.mode == "api":
            return self._transcribe_api(audio_path)
        elif self.mode == "qwen":
            return self._transcribe_qwen(audio_path)
        else:
            return self._transcribe_local(audio_path)
    
    def _transcribe_api(self, audio_path: str) -> str:
        """使用OpenAI Whisper API转写"""
        logger.info(f"Transcribing via Whisper API: {audio_path}")
        
        try:
            import openai
        except ImportError:
            raise RuntimeError("openai package not installed. Run: pip install openai")
        
        client = openai.OpenAI(api_key=self.api_key)
        
        with open(audio_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language=self.language if self.language != "auto" else None,
                response_format="text"
            )
        
        result = transcript if isinstance(transcript, str) else transcript.text
        logger.info(f"Transcription complete: {len(result)} chars")
        return result

    def _transcribe_qwen(self, audio_path: str) -> str:
        """调用 Qwen3-ASR FastAPI 服务，失败时自动回退到本地 Whisper"""
        import requests

        url = f"{QWEN_ASR_BASE_URL}/v1/audio/transcriptions"
        lang = None if self.language == "auto" else self.language

        try:
            logger.info(f"Transcribing via Qwen3-ASR: {audio_path}")
            with open(audio_path, "rb") as f:
                files = {"file": f}
                data = {"language": lang} if lang else {}
                response = requests.post(
                    url, files=files, data=data, timeout=180
                )

            if response.status_code == 200:
                result = response.json()["text"]
                logger.info(f"Qwen3-ASR transcription complete: {len(result)} chars")
                return result
            else:
                logger.warning(
                    f"Qwen3-ASR returned {response.status_code}: {response.text}. "
                    "Falling back to local Whisper."
                )
                return self._transcribe_local(audio_path)

        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            logger.warning(
                f"Qwen3-ASR service unavailable ({e}). "
                "Falling back to local Whisper."
            )
            return self._transcribe_local(audio_path)

    def _transcribe_local(self, audio_path: str) -> str:
        """使用本地Whisper模型转写（自动检测GPU，优先使用CUDA加速）"""
        logger.info(f"Transcribing via local Whisper ({self.model_size}): {audio_path}")
        
        try:
            import whisper
            import torch
        except ImportError as e:
            raise RuntimeError(f"Required package not installed: {e}. Run: pip install openai-whisper torch")
        
        # 自动检测GPU可用性
        device = "cuda" if torch.cuda.is_available() else "cpu"
        fp16 = device == "cuda"  # GPU时启用fp16加速，CPU时用fp32保证兼容性
        
        if device == "cuda":
            gpu_name = torch.cuda.get_device_name(0)
            logger.info(f"🚀 Using GPU: {gpu_name}")
        else:
            logger.info("⚠️ GPU not available, using CPU (slower)")
        
        # 加载模型并指定设备（whisper.load_model支持device参数）
        model = whisper.load_model(self.model_size, device=device)
        
        result = model.transcribe(
            audio_path,
            language=self.language if self.language != "auto" else None,
            fp16=fp16
        )
        
        text = result["text"]
        logger.info(f"Transcription complete: {len(text)} chars")
        return text
    
    def transcribe_with_timestamps(self, audio_path: str) -> list[dict]:
        """
        语音转文字（带时间戳）

        Args:
            audio_path: 音频文件路径

        Returns:
            分段转写结果，每段包含start, end, text
        """
        if self.mode == "api":
            return self._transcribe_api_with_timestamps(audio_path)
        elif self.mode == "qwen":
            # Qwen3-ASR 不支持 timestamps，回退到本地 Whisper
            logger.info("Qwen3-ASR doesn't support timestamps, falling back to local Whisper")
            return self._transcribe_local_with_timestamps(audio_path)
        else:
            return self._transcribe_local_with_timestamps(audio_path)

    def _transcribe_api_with_timestamps(self, audio_path: str) -> list[dict]:
        """使用 OpenAI Whisper API 转写（带时间戳）"""
        logger.info(f"Transcribing with timestamps via API: {audio_path}")
        try:
            import openai
        except ImportError:
            raise RuntimeError("openai package not installed")

        client = openai.OpenAI(api_key=self.api_key)

        with open(audio_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language=self.language if self.language != "auto" else None,
                response_format="verbose_json",
                timestamp_granularities=["segment"]
            )

        segments = []
        for seg in transcript.segments:
            segments.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text.strip()
            })
        return segments

    def _transcribe_local_with_timestamps(self, audio_path: str) -> list[dict]:
        """使用本地 Whisper 模型转写（带时间戳）"""
        logger.info(f"Transcribing with timestamps via local Whisper: {audio_path}")
        try:
            import whisper
            import torch
        except ImportError:
            raise RuntimeError("whisper package not installed")

        device = "cuda" if torch.cuda.is_available() else "cpu"
        fp16 = device == "cuda"

        if device == "cuda":
            logger.info(f"🚀 Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            logger.info("⚠️ GPU not available, using CPU")

        model = whisper.load_model(self.model_size, device=device)
        result = model.transcribe(
            audio_path,
            language=self.language if self.language != "auto" else None,
            word_timestamps=True,
            fp16=fp16
        )

        segments = []
        for seg in result["segments"]:
            segments.append({
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip()
            })
        return segments
