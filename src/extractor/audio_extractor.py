"""音视频提取模块 - 使用yt-dlp和ffmpeg提取音频"""

import os
import tempfile
import subprocess
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class AudioExtractor:
    """音频提取器，支持从URL和本地文件提取音频"""
    
    SUPPORTED_URL_SCHEMES = [
        "http", "https",  # 通用视频
        "youtube", "yt",  # YouTube
        "bilibili", "b23",  # B站
    ]
    
    def __init__(
        self,
        output_dir: Optional[Path] = None,
        output_format: str = "mp3",
        audio_bitrate: str = "128k"
    ):
        """
        初始化音频提取器
        
        Args:
            output_dir: 输出目录，None则使用系统临时目录
            output_format: 输出音频格式
            audio_bitrate: 音频比特率
        """
        self.output_dir = output_dir or Path(tempfile.gettempdir()) / "video_reader_mcp"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.output_format = output_format
        self.audio_bitrate = audio_bitrate
    
    def _is_url(self, source: str) -> bool:
        """判断是否为URL"""
        return source.startswith(("http://", "https://", "youtube:", "yt:", "bilibili:", "b23:"))
    
    def _get_output_path(self, video_id: str) -> Path:
        """生成输出文件路径"""
        return self.output_dir / f"{video_id}.{self.output_format}"
    
    def _extract_video_id(self, url: str) -> str:
        """从URL提取视频ID"""
        import hashlib
        # 用URL的hash作为简单ID
        return hashlib.md5(url.encode()).hexdigest()[:12]
    
    def extract_from_url(self, video_url: str) -> str:
        """
        从视频URL提取音频
        
        Args:
            video_url: 视频URL，支持YouTube、B站等
            
        Returns:
            提取的音频文件路径
        """
        if not self._is_url(video_url):
            raise ValueError(f"Invalid URL: {video_url}")
        
        video_id = self._get_video_id_from_url(video_url)
        output_path = self._get_output_path(video_id)
        
        if output_path.exists():
            logger.info(f"Using cached audio: {output_path}")
            return str(output_path)
        
        logger.info(f"Extracting audio from URL: {video_url}")
        
        # 使用yt-dlp下载并提取音频
        cmd = [
            "yt-dlp",
            "-x",  # 提取音频
            "--audio-format", self.output_format,
            "--audio-quality", "0",  # 最高质量
            "-o", str(output_path.with_suffix(".%(ext)s")),
            video_url
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=600  # 10 min timeout for download
            )
            logger.info(f"Audio extracted successfully: {output_path}")
            return str(output_path)
        except subprocess.TimeoutExpired:
            logger.error(f"yt-dlp timed out after 600s")
            raise RuntimeError("Audio extraction timed out (600s). Try a shorter video.")
        except subprocess.CalledProcessError as e:
            logger.error(f"yt-dlp failed: {e.stderr}")
            raise RuntimeError(f"Failed to extract audio: {e.stderr}")
        except FileNotFoundError:
            raise RuntimeError("yt-dlp not found. Please install: pip install yt-dlp")
    
    def _get_video_id_from_url(self, url: str) -> str:
        """从URL提取视频标识符"""
        # 简化实现，实际可用yt-dlp --get-id
        return self._extract_video_id(url)
    
    def extract_from_file(self, file_path: str) -> str:
        """
        从本地视频文件提取音频
        
        Args:
            file_path: 本地视频文件路径
            
        Returns:
            提取的音频文件路径
        """
        input_path = Path(file_path)
        
        if not input_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        video_id = input_path.stem
        output_path = self._get_output_path(video_id)
        
        if output_path.exists():
            logger.info(f"Using cached audio: {output_path}")
            return str(output_path)
        
        logger.info(f"Extracting audio from file: {file_path}")
        
        # 使用ffmpeg提取音频
        cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-vn",  # 禁用视频
            "-acodec", "libmp3lame" if self.output_format == "mp3" else "copy",
            "-ab", self.audio_bitrate,
            "-y",  # 覆盖输出
            str(output_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=300  # 5 min timeout for conversion
            )
            logger.info(f"Audio extracted successfully: {output_path}")
            return str(output_path)
        except subprocess.TimeoutExpired:
            logger.error(f"ffmpeg timed out after 300s")
            raise RuntimeError("Audio conversion timed out (300s). File may be too large.")
        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg failed: {e.stderr}")
            raise RuntimeError(f"Failed to extract audio: {e.stderr}")
        except FileNotFoundError:
            raise RuntimeError("ffmpeg not found. Please install ffmpeg")
    
    def cleanup(self, audio_path: str):
        """清理临时音频文件"""
        try:
            path = Path(audio_path)
            if path.exists() and str(path).startswith(str(self.output_dir)):
                path.unlink()
                logger.info(f"Cleaned up: {audio_path}")
            else:
                logger.debug(f"Skipped cleanup (not in temp dir or does not exist): {audio_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup {audio_path}: {e}")
