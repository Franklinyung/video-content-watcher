"""Video Reader MCP - Wrapper package

Supports: import video_reader_mcp
"""

import sys
from pathlib import Path

# Ensure parent video-reader/ is in path so 'src' can be imported as a package
_VIDEO_ROOT = Path(__file__).parent.parent.parent  # video-reader/
if str(_VIDEO_ROOT) not in sys.path:
    sys.path.insert(0, str(_VIDEO_ROOT))

# Re-export from src package
from src import (
    VideoReaderMCP,
    Config,
    AudioExtractor,
    CommentExtractor,
    Comment,
    WhisperClient,
    LLMAnalyzer,
    ReportGenerator,
)
from src.config import default_config

__all__ = [
    "VideoReaderMCP",
    "Config",
    "default_config",
    "AudioExtractor",
    "CommentExtractor",
    "Comment",
    "WhisperClient",
    "LLMAnalyzer",
    "ReportGenerator",
]
