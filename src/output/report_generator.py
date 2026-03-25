"""报告生成模块 - 生成结构化的Markdown分析报告"""

from datetime import datetime
from typing import Optional, Any
import logging

logger = logging.getLogger(__name__)


class ReportGenerator:
    """分析报告生成器"""
    
    def __init__(self, title: str = "视频内容分析报告"):
        """
        初始化报告生成器
        
        Args:
            title: 报告标题
        """
        self.title = title
    
    def generate(
        self,
        analysis: dict,
        source_url: Optional[str] = None,
        video_title: Optional[str] = None,
        duration: Optional[str] = None,
        transcription_length: int = 0,
        comment_source: Optional[str] = None,
        comment_count: int = 0
    ) -> str:
        """
        生成结构化Markdown报告
        
        Args:
            analysis: 分析结果字典
            source_url: 视频来源URL
            video_title: 视频标题
            duration: 视频时长
            transcription_length: 转写文本长度
            comment_source: 评论来源（如"B站弹幕"、"YouTube评论"）
            comment_count: 评论/弹幕数量
            
        Returns:
            Markdown格式的报告
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        report = f"""# {self.title}

> 生成时间: {now}

"""
        
        # 基本信息
        if source_url or video_title or duration:
            report += self._generate_basic_info(
                source_url, video_title, duration, transcription_length,
                comment_source, comment_count
            )
        
        # 核心内容
        report += self._generate_summary(analysis.get("summary", ""))
        
        # 观众热门话题（如果有弹幕/评论数据）
        if analysis.get("hot_topics"):
            report += self._generate_hot_topics(analysis["hot_topics"])
        
        # 精选热门评论/弹幕
        if analysis.get("popular_comments"):
            report += self._generate_popular_comments(
                analysis["popular_comments"], comment_source
            )
        
        # 关键要点
        if analysis.get("key_takeaways"):
            report += self._generate_key_takeaways(analysis["key_takeaways"])
        
        # 主要观点
        if analysis.get("main_points"):
            report += self._generate_main_points(analysis["main_points"])
        
        # 正面评价
        if analysis.get("pros"):
            report += self._generate_pros(analysis["pros"])
        
        # 反面评价
        if analysis.get("cons"):
            report += self._generate_cons(analysis["cons"])
        
        # 目标受众
        if analysis.get("target_audience"):
            report += self._generate_target_audience(analysis["target_audience"])
        
        # 页脚
        report += "\n---\n\n*由视频快速阅读MCP生成*\n"
        
        return report
    
    def _generate_basic_info(
        self,
        source_url: Optional[str],
        video_title: Optional[str],
        duration: Optional[str],
        transcription_length: int,
        comment_source: Optional[str] = None,
        comment_count: int = 0
    ) -> str:
        """生成基本信息部分"""
        info = "## 基本信息\n\n"
        
        if video_title:
            info += f"- **标题**: {video_title}\n"
        
        if source_url:
            info += f"- **来源**: [{source_url}]({source_url})\n"
        
        if duration:
            info += f"- **时长**: {duration}\n"
        
        if transcription_length:
            info += f"- **转写长度**: {transcription_length:,} 字符\n"
        
        if comment_source and comment_count > 0:
            info += f"- **{comment_source}**: {comment_count} 条\n"
        
        info += "\n"
        return info
    
    def _generate_summary(self, summary: str) -> str:
        """生成核心内容摘要"""
        if not summary:
            return ""
        
        return f"""## 核心内容摘要

{summary}

"""

    def _generate_hot_topics(self, topics: Any) -> str:
        """生成观众热门话题"""
        if not topics:
            return ""
        
        items = self._format_list(topics)
        
        return f"""## 🔥 观众热门话题

{items}

"""

    def _generate_popular_comments(self, comments: Any, source_type: Optional[str]) -> str:
        """生成精选热门评论/弹幕"""
        if not comments:
            return ""
        
        # 根据来源类型确定标题
        if source_type == "bilibili_danmaku" or source_type == "B站弹幕":
            title = "🎉 热门弹幕"
        elif source_type == "youtube_comments" or source_type == "YouTube评论":
            title = "💬 热门评论"
        else:
            title = "💬 热门观众反馈"
        
        items = self._format_list(comments)
        
        return f"""## {title}

{items}

"""
    
    def _generate_key_takeaways(self, takeaways: Any) -> str:
        """生成关键要点"""
        if not takeaways:
            return ""
        
        items = self._format_list(takeaways)
        
        return f"""## 关键要点

{items}

"""
    
    def _generate_main_points(self, points: Any) -> str:
        """生成主要观点"""
        if not points:
            return ""
        
        items = self._format_list(points)
        
        return f"""## 主要观点

{items}

"""
    
    def _generate_pros(self, pros: Any) -> str:
        """生成正面评价"""
        if not pros:
            return ""
        
        items = self._format_list(pros)
        
        return f"""## 正面评价 ✅

{items}

"""
    
    def _generate_cons(self, cons: Any) -> str:
        """生成反面评价"""
        if not cons:
            return ""
        
        items = self._format_list(cons)
        
        return f"""## 反面评价 ⚠️

{items}

"""
    
    def _generate_target_audience(self, audience: Any) -> str:
        """生成目标受众"""
        if not audience:
            return ""
        
        audience_text = self._format_as_text(audience)
        
        return f"""## 适合人群

{audience_text}

"""
    
    def _format_list(self, items: Any) -> str:
        """格式化列表项"""
        if isinstance(items, str):
            return f"- {items}"
        elif isinstance(items, list):
            return "\n".join(f"- {item}" for item in items)
        elif isinstance(items, dict):
            # 如果是字典，尝试提取值
            return "\n".join(f"- {v}" for v in items.values())
        else:
            return f"- {items}"
    
    def _format_as_text(self, item: Any) -> str:
        """格式化文本"""
        if isinstance(item, str):
            return item
        elif isinstance(item, list):
            return "、".join(str(i) for i in item)
        else:
            return str(item)
    
    def generate_quick_summary(self, analysis: dict) -> str:
        """
        生成快速摘要（简化版）
        
        Args:
            analysis: 分析结果字典
            
        Returns:
            简化版Markdown报告
        """
        summary = analysis.get("summary", "")
        pros = self._format_list(analysis.get("pros", [])) if analysis.get("pros") else ""
        cons = self._format_list(analysis.get("cons", [])) if analysis.get("cons") else ""
        audience = analysis.get("target_audience", "")
        
        report = f"""## 视频摘要

{summary}

"""
        
        if pros:
            report += f"**亮点**: {pros}\n\n"
        
        if cons:
            report += f"**问题**: {cons}\n\n"
        
        if audience:
            report += f"**适合**: {audience}\n"
        
        return report
