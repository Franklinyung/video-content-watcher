"""评论/弹幕提取模块 - 获取B站弹幕和YouTube评论"""

import re
import json
import urllib.request
import urllib.parse
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import logging
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)


@dataclass
class Comment:
    """评论/弹幕数据类"""
    text: str
    author: Optional[str] = None
    timestamp: Optional[int] = None
    likes: Optional[int] = None
    
    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "author": self.author,
            "timestamp": self.timestamp,
            "likes": self.likes
        }


class CommentExtractor:
    """评论提取器 - 支持B站弹幕和YouTube评论"""
    
    def __init__(self, max_comments: int = 100):
        """
        初始化评论提取器
        
        Args:
            max_comments: 最大提取评论/弹幕数量
        """
        self.max_comments = max_comments
    
    def extract(self, url: str) -> Tuple[str, List[Comment]]:
        """
        根据URL类型提取评论或弹幕
        
        Args:
            url: 视频URL
            
        Returns:
            (来源类型, 评论列表) 的元组
            来源类型: "bilibili_danmaku" | "youtube_comments" | "unknown"
        """
        if self._is_bilibili(url):
            comments = self._extract_bilibili_danmaku(url)
            return ("bilibili_danmaku", comments)
        elif self._is_youtube(url):
            comments = self._extract_youtube_comments(url)
            return ("youtube_comments", comments)
        else:
            logger.warning(f"Unknown URL type, cannot extract comments: {url}")
            return ("unknown", [])
    
    def _is_bilibili(self, url: str) -> bool:
        """判断是否为B站URL"""
        return "bilibili.com" in url or "b23.tv" in url
    
    def _is_youtube(self, url: str) -> bool:
        """判断是否为YouTube URL"""
        return "youtube.com" in url or "youtu.be" in url
    
    def _extract_bilibili_danmaku(self, url: str) -> List[Comment]:
        """
        提取B站视频弹幕
        
        Args:
            url: B站视频URL
            
        Returns:
            弹幕列表
        """
        try:
            # 提取BV号
            bv_match = re.search(r'BV[a-zA-Z0-9]+', url)
            if not bv_match:
                logger.warning(f"Could not extract BV ID from URL: {url}")
                return []
            
            bvid = bv_match.group(0)
            logger.info(f"Extracting danmaku for BVID: {bvid}")
            
            # 获取视频信息，提取cid
            cid = self._get_bilibili_cid(bvid)
            if not cid:
                logger.warning(f"Could not get CID for {bvid}")
                return []
            
            # 获取弹幕
            danmaku_url = f"https://api.bilibili.com/x/v1/dm/list.so?oid={cid}"
            
            req = urllib.request.Request(
                danmaku_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Referer": "https://www.bilibili.com/"
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                # B站弹幕API返回的是XML格式
                xml_content = response.read()
                
                # 解析XML
                return self._parse_bilibili_danmaku_xml(xml_content)
                
        except Exception as e:
            logger.error(f"Failed to extract Bilibili danmaku: {e}")
            return []
    
    def _get_bilibili_cid(self, bvid: str) -> Optional[str]:
        """
        获取B站视频的CID
        
        Args:
            bvid: BV号
            
        Returns:
            CID字符串或None
        """
        try:
            api_url = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
            
            req = urllib.request.Request(
                api_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Referer": "https://www.bilibili.com/"
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get('code') == 0:
                    # 获取第一个分P的cid
                    cid = data['data'].get('cid')
                    if cid:
                        return str(cid)
                    # 如果是多P视频，获取第一P
                    pages = data['data'].get('pages', [])
                    if pages:
                        return str(pages[0].get('cid'))
                return None
                
        except Exception as e:
            logger.error(f"Failed to get CID for {bvid}: {e}")
            return None
    
    def _parse_bilibili_danmaku_xml(self, xml_content: bytes) -> List[Comment]:
        """
        解析B站弹幕XML
        
        Args:
            xml_content: XML字节内容
            
        Returns:
            弹幕列表
        """
        comments = []
        
        try:
            # B站返回的XML可能包含BOM，需要处理
            if xml_content.startswith(b'\xef\xbb\xbf'):
                xml_content = xml_content[3:]
            
            # 尝试多种编码
            for encoding in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
                try:
                    xml_str = xml_content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                xml_str = xml_content.decode('utf-8', errors='ignore')
            
            root = ET.fromstring(xml_str)
            
            for d in root.findall('.//d'):
                text = d.text or ""
                if not text.strip():
                    continue
                
                # 解析属性 p="时间,模式,字体大小,颜色,时间戳,弹幕池,用户ID,rowID"
                p_attr = d.get('p', '')
                attrs = p_attr.split(',') if p_attr else []
                
                timestamp = None
                if len(attrs) >= 5:
                    try:
                        timestamp = int(attrs[4])
                    except ValueError:
                        pass
                
                comments.append(Comment(
                    text=text.strip(),
                    timestamp=timestamp
                ))
                
                if len(comments) >= self.max_comments:
                    break
            
            logger.info(f"Extracted {len(comments)} danmaku comments")
            return comments
            
        except Exception as e:
            logger.error(f"Failed to parse danmaku XML: {e}")
            return []
    
    def _extract_youtube_comments(self, url: str) -> List[Comment]:
        """
        提取YouTube视频评论
        
        注意：YouTube评论需要API key或使用第三方库如youtube-comment-downloader
        这里使用简单的HTML抓取方法（可能不稳定）
        
        Args:
            url: YouTube视频URL
            
        Returns:
            评论列表
        """
        try:
            # 尝试使用 yt-dlp 提取评论
            import subprocess
            import tempfile
            import os
            
            logger.info(f"Extracting YouTube comments from: {url}")
            
            # 创建临时文件存储评论
            with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                temp_file = f.name
            
            try:
                # 使用 yt-dlp 的 --write-comments 选项
                # 注意：这需要较新版本的 yt-dlp
                cmd = [
                    "yt-dlp",
                    "--write-comments",
                    "--extractor-args", "youtube:max_comments=50",
                    "--skip-download",
                    "--print", "%(comments)j",
                    "-o", temp_file.replace('.json', ''),
                    url
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                # 解析输出中的评论JSON
                comments = []
                
                # yt-dlp 的评论输出格式
                if result.stdout:
                    try:
                        # 尝试从输出中解析JSON
                        lines = result.stdout.strip().split('\n')
                        for line in lines:
                            line = line.strip()
                            if line and line.startswith('[') and line.endswith(']'):
                                data = json.loads(line)
                                if isinstance(data, list):
                                    for item in data[:self.max_comments]:
                                        if isinstance(item, dict):
                                            comments.append(Comment(
                                                text=item.get('text', ''),
                                                author=item.get('author', ''),
                                                likes=item.get('like_count')
                                            ))
                                break
                    except json.JSONDecodeError:
                        pass
                
                # 如果上面的方法没有获取到评论，尝试备用方法
                if not comments:
                    comments = self._extract_youtube_comments_fallback(url)
                
                logger.info(f"Extracted {len(comments)} YouTube comments")
                return comments[:self.max_comments]
                
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception as e:
            logger.error(f"Failed to extract YouTube comments: {e}")
            return []
    
    def _extract_youtube_comments_fallback(self, url: str) -> List[Comment]:
        """
        备用方法提取YouTube评论 - 使用 youtube-comment-downloader 如果可用
        
        Args:
            url: YouTube视频URL
            
        Returns:
            评论列表
        """
        comments = []
        
        try:
            # 尝试导入 youtube-comment-downloader
            from youtube_comment_downloader import YoutubeCommentDownloader
            
            downloader = YoutubeCommentDownloader()
            
            # 提取视频ID
            video_id = self._extract_youtube_video_id(url)
            if not video_id:
                return []
            
            # 获取评论
            for comment in downloader.get_comments_from_url(url, sort_by=0):
                comments.append(Comment(
                    text=comment.get('text', ''),
                    author=comment.get('author', ''),
                    likes=comment.get('votes')
                ))
                
                if len(comments) >= self.max_comments:
                    break
            
            return comments
            
        except ImportError:
            logger.debug("youtube-comment-downloader not installed, skipping fallback")
            return []
        except Exception as e:
            logger.error(f"Fallback extraction failed: {e}")
            return []
    
    def _extract_youtube_video_id(self, url: str) -> Optional[str]:
        """
        从YouTube URL提取视频ID
        
        Args:
            url: YouTube URL
            
        Returns:
            视频ID或None
        """
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/shorts/([a-zA-Z0-9_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def format_comments_for_analysis(self, source_type: str, comments: List[Comment]) -> str:
        """
        将评论格式化为适合LLM分析的文本
        
        Args:
            source_type: 来源类型
            comments: 评论列表
            
        Returns:
            格式化后的文本
        """
        if not comments:
            return ""
        
        if source_type == "bilibili_danmaku":
            header = "【B站弹幕数据】"
        elif source_type == "youtube_comments":
            header = "【YouTube评论数据】"
        else:
            header = "【用户评论数据】"
        
        lines = [header, f"共 {len(comments)} 条:\n"]
        
        for i, comment in enumerate(comments, 1):
            text = comment.text.replace('\n', ' ').strip()
            if text:
                lines.append(f"{i}. {text}")
        
        return '\n'.join(lines)


# 便捷函数
def extract_comments(url: str, max_comments: int = 100) -> Tuple[str, List[Comment]]:
    """
    便捷函数 - 提取视频评论/弹幕
    
    Args:
        url: 视频URL
        max_comments: 最大提取数量
        
    Returns:
        (来源类型, 评论列表)
    """
    extractor = CommentExtractor(max_comments=max_comments)
    return extractor.extract(url)
