"""视频快速阅读MCP - 主模块

将长视频快速提取核心内容，生成结构化的分析报告
"""

from .config import Config, default_config
from .extractor.audio_extractor import AudioExtractor
from .extractor.comment_extractor import CommentExtractor, Comment
from .transcription.whisper_client import WhisperClient
from .analyzer.llm_analyzer import LLMAnalyzer
from .output.report_generator import ReportGenerator


class VideoReaderMCP:
    """视频快速阅读MCP主类"""
    
    def __init__(
        self,
        config: Config = None,
        whisper_mode: str = None,
        whisper_api_key: str = None,
        whisper_model_size: str = "base",
        llm_api_key: str = None,
        llm_base_url: str = "https://api.minimaxi.com/anthropic",
        llm_model: str = "MiniMax-M2.7",
        llm_provider: str = "minimax"
    ):
        """
        初始化视频快速阅读MCP
        
        Args:
            config: 配置对象，为None则使用默认配置
            whisper_mode: "api" 或 "local"
            whisper_api_key: Whisper API密钥
            whisper_model_size: 本地Whisper模型大小
            llm_api_key: LLM API密钥
            llm_base_url: LLM API基础URL
            llm_model: LLM模型名称
            llm_provider: "minimax" 或 "openai"
        """
        self.config = config or default_config
        
        # 初始化各模块
        self.audio_extractor = AudioExtractor(
            output_dir=self.config.temp_dir,
            output_format=self.config.output_format,
            audio_bitrate=self.config.audio_bitrate
        )
        
        self.comment_extractor = CommentExtractor(max_comments=100)
        
        self.whisper = WhisperClient(
            mode=whisper_mode or self.config.whisper_mode,
            api_key=whisper_api_key or self.config.whisper_api_key,
            model_size=whisper_model_size or self.config.whisper_model_size
        )
        
        self.analyzer = LLMAnalyzer(
            api_key=llm_api_key or self.config.llm_api_key,
            base_url=llm_base_url or self.config.llm_base_url,
            model=llm_model or self.config.llm_model,
            provider=llm_provider or self.config.llm_provider
        )
        
        self.report_generator = ReportGenerator()
    
    def process_url(
        self,
        video_url: str,
        generate_report: bool = True,
        cleanup: bool = True,
        extract_comments: bool = True
    ) -> dict:
        """
        处理视频URL
        
        Args:
            video_url: 视频URL
            generate_report: 是否生成报告
            cleanup: 处理后是否清理临时文件
            extract_comments: 是否提取评论/弹幕数据
            
        Returns:
            包含audio_path, transcription, analysis, report, comments的字典
        """
        result = {"source_url": video_url}
        
        # 1. 提取音频
        audio_path = self.audio_extractor.extract_from_url(video_url)
        result["audio_path"] = audio_path
        
        # 2. 提取评论/弹幕（并行处理，不阻塞音频处理）
        comments_data = []
        comment_source = None
        if extract_comments:
            try:
                comment_source, comments_data = self.comment_extractor.extract(video_url)
                result["comment_source"] = comment_source
                result["comments"] = [c.to_dict() for c in comments_data]
                result["comment_count"] = len(comments_data)
            except Exception as e:
                # 评论提取失败不应影响主流程
                import logging
                logging.getLogger(__name__).warning(f"Comment extraction failed: {e}")
        
        try:
            # 3. 语音转写
            transcription = self.whisper.transcribe(audio_path)
            result["transcription"] = transcription
            result["transcription_length"] = len(transcription)
            
            # 4. AI分析（结合评论数据如果有）
            if comments_data:
                comments_text = self.comment_extractor.format_comments_for_analysis(
                    comment_source, comments_data
                )
                analysis = self.analyzer.analyze_with_comments(transcription, comments_text)
            else:
                analysis = self.analyzer.analyze(transcription)
            result["analysis"] = analysis
            
            # 5. 生成报告
            if generate_report:
                # 格式化评论来源显示名称
                display_source = None
                if comment_source == "bilibili_danmaku":
                    display_source = "B站弹幕"
                elif comment_source == "youtube_comments":
                    display_source = "YouTube评论"
                
                report = self.report_generator.generate(
                    analysis=analysis,
                    source_url=video_url,
                    transcription_length=len(transcription),
                    comment_source=display_source,
                    comment_count=len(comments_data)
                )
                result["report"] = report
            
        finally:
            if cleanup:
                self.audio_extractor.cleanup(audio_path)
        
        return result
    
    def process_file(
        self,
        file_path: str,
        generate_report: bool = True,
        cleanup: bool = True
    ) -> dict:
        """
        处理本地视频文件
        
        Args:
            file_path: 本地视频文件路径
            generate_report: 是否生成报告
            cleanup: 处理后是否清理临时文件
            
        Returns:
            包含audio_path, transcription, analysis, report的字典
        """
        result = {"source_file": file_path}
        
        # 1. 提取音频
        audio_path = self.audio_extractor.extract_from_file(file_path)
        result["audio_path"] = audio_path
        
        try:
            # 2. 语音转写
            transcription = self.whisper.transcribe(audio_path)
            result["transcription"] = transcription
            result["transcription_length"] = len(transcription)
            
            # 3. AI分析
            analysis = self.analyzer.analyze(transcription)
            result["analysis"] = analysis
            
            # 4. 生成报告
            if generate_report:
                report = self.report_generator.generate(
                    analysis=analysis,
                    source_url=f"file://{file_path}",
                    video_title=file_path.split("/")[-1],
                    transcription_length=len(transcription)
                )
                result["report"] = report
            
        finally:
            if cleanup:
                self.audio_extractor.cleanup(audio_path)
        
        return result
    
    def transcribe_only(self, source: str, is_url: bool = True) -> str:
        """
        仅转写（不分析）
        
        Args:
            source: 视频URL或文件路径
            is_url: True为URL，False为本地文件
            
        Returns:
            转写文本
        """
        if is_url:
            audio_path = self.audio_extractor.extract_from_url(source)
        else:
            audio_path = self.audio_extractor.extract_from_file(source)
        
        try:
            return self.whisper.transcribe(audio_path)
        finally:
            self.audio_extractor.cleanup(audio_path)
    
    def analyze_text(self, text: str, generate_report: bool = True) -> dict:
        """
        直接分析文本（跳过音视频处理）
        
        Args:
            text: 待分析的文本
            generate_report: 是否生成报告
            
        Returns:
            包含analysis和可选report的字典
        """
        analysis = self.analyzer.analyze(text)
        result = {"analysis": analysis}
        
        if generate_report:
            result["report"] = self.report_generator.generate(
                analysis=analysis,
                transcription_length=len(text)
            )
        
        return result


__all__ = [
    "VideoReaderMCP",
    "Config",
    "AudioExtractor",
    "CommentExtractor",
    "Comment",
    "WhisperClient",
    "LLMAnalyzer",
    "ReportGenerator"
]
