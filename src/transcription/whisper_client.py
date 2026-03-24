"""语音转写模块 - 使用Whisper进行语音识别"""

import os
import tempfile
import subprocess
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class WhisperClient:
    """Whisper语音识别客户端，支持API和本地模式"""
    
    def __init__(
        self,
        mode: str = "api",
        api_key: Optional[str] = None,
        model_size: str = "base",
        language: str = "auto"
    ):
        """
        初始化Whisper客户端
        
        Args:
            mode: "api" 使用OpenAI Whisper API, "local" 使用本地模型
            api_key: Whisper API密钥（API模式必需）
            model_size: 本地模型大小（base, small, medium, large）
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
    
    def _transcribe_local(self, audio_path: str) -> str:
        """使用本地Whisper模型转写"""
        logger.info(f"Transcribing via local Whisper ({self.model_size}): {audio_path}")
        
        try:
            import whisper
        except ImportError:
            raise RuntimeError("whisper package not installed. Run: pip install openai-whisper")
        
        model = whisper.load_model(self.model_size)
        
        result = model.transcribe(
            audio_path,
            language=self.language if self.language != "auto" else None,
            fp16=False  # 使用fp32兼容更多设备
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
            # API模式需要使用verbose参数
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
        else:
            # 本地模式
            logger.info(f"Transcribing with timestamps via local model: {audio_path}")
            try:
                import whisper
            except ImportError:
                raise RuntimeError("whisper package not installed")
            
            model = whisper.load_model(self.model_size)
            result = model.transcribe(
                audio_path,
                language=self.language if self.language != "auto" else None,
                word_timestamps=True,
                fp16=False
            )
            
            segments = []
            for seg in result["segments"]:
                segments.append({
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"].strip()
                })
            return segments
