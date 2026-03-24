"""视频快速阅读MCP - 测试套件"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

from src.config import Config
from src.extractor.audio_extractor import AudioExtractor
from src.transcription.whisper_client import WhisperClient
from src.analyzer.llm_analyzer import LLMAnalyzer
from src.output.report_generator import ReportGenerator


class TestConfig:
    """配置测试"""
    
    def test_config_from_defaults(self):
        """测试默认配置"""
        config = Config()
        assert config.llm_provider in ["minimax", "openai"]
        assert config.whisper_mode in ["api", "local"]
    
    def test_config_temp_dir(self):
        """测试临时目录创建"""
        config = Config()
        assert config.temp_dir.exists()
    
    def test_config_validation(self):
        """测试配置验证"""
        config = Config()
        config.llm_api_key = "test-key"
        config.whisper_api_key = "test-key"  # whisper_mode=api requires this
        errors = config.validate()
        assert len(errors) == 0


class TestAudioExtractor:
    """音频提取器测试"""
    
    def test_is_url(self):
        """测试URL判断"""
        extractor = AudioExtractor()
        assert extractor._is_url("https://youtube.com/watch?v=xxx")
        assert extractor._is_url("http://example.com/video.mp4")
        assert not extractor._is_url("/path/to/video.mp4")
        assert not extractor._is_url("video.mp4")
    
    def test_extract_from_invalid_url(self):
        """测试无效URL处理"""
        extractor = AudioExtractor()
        with pytest.raises(ValueError):
            extractor.extract_from_url("not-a-url")
    
    def test_extract_from_nonexistent_file(self):
        """测试不存在的文件"""
        extractor = AudioExtractor()
        with pytest.raises(FileNotFoundError):
            extractor.extract_from_file("/nonexistent/file.mp4")


class TestWhisperClient:
    """Whisper客户端测试"""
    
    def test_init_api_mode(self):
        """测试API模式初始化"""
        client = WhisperClient(mode="api", api_key="test-key")
        assert client.mode == "api"
        assert client.api_key == "test-key"
    
    def test_init_local_mode(self):
        """测试本地模式初始化"""
        client = WhisperClient(mode="local", model_size="base")
        assert client.mode == "local"
        assert client.model_size == "base"
    
    def test_transcribe_nonexistent_file(self):
        """测试不存在的文件"""
        client = WhisperClient(mode="api")
        with pytest.raises(FileNotFoundError):
            client.transcribe("/nonexistent/audio.mp3")


class TestLLMAnalyzer:
    """LLM分析器测试"""
    
    def test_init(self):
        """测试初始化"""
        analyzer = LLMAnalyzer(
            api_key="test-key",
            base_url="https://api.test.com",
            model="test-model",
            provider="minimax"
        )
        assert analyzer.api_key == "test-key"
        assert analyzer.base_url == "https://api.test.com"
        assert analyzer.model == "test-model"
        assert analyzer.provider == "minimax"
    
    def test_analyze_empty_text(self):
        """测试空文本处理"""
        analyzer = LLMAnalyzer(api_key="test-key")
        with pytest.raises(ValueError):
            analyzer.analyze("")
        
        with pytest.raises(ValueError):
            analyzer.analyze("   ")


class TestReportGenerator:
    """报告生成器测试"""
    
    def test_init(self):
        """测试初始化"""
        generator = ReportGenerator(title="Test Report")
        assert generator.title == "Test Report"
    
    def test_generate_with_empty_analysis(self):
        """测试空分析结果"""
        generator = ReportGenerator()
        report = generator.generate({})
        assert "Test Report" in generator.title or "# " in report
    
    def test_generate_full_analysis(self):
        """测试完整分析报告"""
        generator = ReportGenerator()
        analysis = {
            "summary": "测试摘要",
            "main_points": ["观点1", "观点2"],
            "pros": ["优点1", "优点2"],
            "cons": ["缺点1", "缺点2"],
            "target_audience": "测试人群",
            "key_takeaways": ["要点1", "要点2"]
        }
        
        report = generator.generate(
            analysis=analysis,
            source_url="https://example.com",
            video_title="测试视频",
            transcription_length=1000
        )
        
        assert "测试摘要" in report
        assert "测试视频" in report
        assert "测试人群" in report
    
    def test_generate_quick_summary(self):
        """测试快速摘要"""
        generator = ReportGenerator()
        analysis = {
            "summary": "测试摘要",
            "pros": ["优点1"],
            "cons": ["缺点1"],
            "target_audience": "测试人群"
        }
        
        summary = generator.generate_quick_summary(analysis)
        assert "测试摘要" in summary
        assert "亮点" in summary or "优点" in summary
    
    def test_format_list_string(self):
        """测试字符串列表格式化"""
        generator = ReportGenerator()
        result = generator._format_list("single item")
        assert "- single item" in result
    
    def test_format_list_list(self):
        """测试列表格式化"""
        generator = ReportGenerator()
        result = generator._format_list(["item1", "item2"])
        assert "- item1" in result
        assert "- item2" in result


class TestVideoReaderMCPIntegration:
    """集成测试（需要真实API）"""
    
    @pytest.fixture
    def mcp(self):
        """创建MCP实例"""
        from src import VideoReaderMCP
        return VideoReaderMCP()
    
    def test_analyze_text_only(self, mcp):
        """测试纯文本分析"""
        test_text = """
        这是一个关于人工智能的讨论。
        主要观点：AI正在改变教育、医疗、金融等行业。
        正面：提高效率，降低成本。
        反面：可能导致失业，隐私问题。
        """
        
        fake_analysis = {
            "summary": "AI正在改变多个行业",
            "main_points": ["AI改变教育", "AI改变医疗", "AI改变金融"],
            "pros": ["提高效率", "降低成本"],
            "cons": ["可能导致失业", "隐私问题"],
            "target_audience": "科技从业者",
            "key_takeaways": ["AI影响广泛", "需要平衡利弊"]
        }
        
        with patch.object(mcp.analyzer, "analyze", return_value=fake_analysis):
            result = mcp.analyze_text(test_text, generate_report=False)
        
        assert "analysis" in result
        assert isinstance(result["analysis"], dict)
        assert result["analysis"]["summary"] == "AI正在改变多个行业"
    
    def test_report_generation(self, mcp):
        """测试报告生成"""
        test_text = "人工智能(AI)是指计算机系统执行通常需要人类智能的任务的能力，如视觉感知、语音识别、决策和语言翻译。"
        
        fake_analysis = {
            "summary": "AI的定义与能力",
            "main_points": ["AI执行人类智能任务"],
            "pros": ["执行复杂任务"],
            "cons": ["存在伦理风险"],
            "target_audience": "一般大众",
            "key_takeaways": ["AI应用广泛"]
        }
        
        with patch.object(mcp.analyzer, "analyze", return_value=fake_analysis):
            result = mcp.analyze_text(test_text, generate_report=True)
        
        assert "report" in result
        assert isinstance(result["report"], str)
        assert len(result["report"]) > 0
        assert "AI的定义与能力" in result["report"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
