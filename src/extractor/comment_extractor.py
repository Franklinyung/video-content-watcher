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
        提取B站视频弹幕（使用新的protobuf API）
        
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
            
            # 获取视频信息，提取cid和弹幕分片数
            video_info = self._get_bilibili_video_info(bvid)
            if not video_info or not video_info.get('cid'):
                logger.warning(f"Could not get video info for {bvid}")
                return []
            
            cid = video_info['cid']
            duration = video_info.get('duration', 0)
            
            # 计算需要的分片数（每6分钟一个分片）
            segment_count = max(1, int(duration / 360) + 1)
            logger.info(f"Video duration: {duration}s, fetching {segment_count} segment(s)")
            
            # 获取所有分片的弹幕
            all_comments = []
            for segment_index in range(1, segment_count + 1):
                comments = self._fetch_bilibili_danmaku_segment(cid, segment_index)
                all_comments.extend(comments)
                if len(all_comments) >= self.max_comments:
                    break
            
            logger.info(f"Extracted {len(all_comments)} danmaku comments")
            return all_comments[:self.max_comments]
                
        except Exception as e:
            logger.error(f"Failed to extract Bilibili danmaku: {e}")
            return []
    
    def _get_bilibili_video_info(self, bvid: str) -> Optional[dict]:
        """
        获取B站视频信息（包含cid和时长）
        
        Args:
            bvid: BV号
            
        Returns:
            视频信息字典或None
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
                    video_data = data['data']
                    cid = video_data.get('cid')
                    duration = video_data.get('duration', 0)
                    
                    # 如果是多P视频，获取第一P
                    if not cid and video_data.get('pages'):
                        pages = video_data['pages']
                        if pages:
                            cid = pages[0].get('cid')
                            duration = pages[0].get('duration', 0)
                    
                    return {
                        'cid': str(cid) if cid else None,
                        'duration': duration,
                        'title': video_data.get('title', ''),
                        'bvid': bvid
                    }
                return None
                
        except Exception as e:
            logger.error(f"Failed to get video info for {bvid}: {e}")
            return None
    
    def _fetch_bilibili_danmaku_segment(self, cid: str, segment_index: int = 1) -> List[Comment]:
        """
        获取B站弹幕分片（新的protobuf格式）
        
        Args:
            cid: 视频CID
            segment_index: 分片索引（从1开始，每6分钟一个分片）
            
        Returns:
            弹幕列表
        """
        try:
            # 使用新的protobuf API
            danmaku_url = f"https://api.bilibili.com/x/v2/dm/web/seg.so?type=1&oid={cid}&pid={cid}&segment_index={segment_index}"
            
            req = urllib.request.Request(
                danmaku_url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Referer": "https://www.bilibili.com/",
                    "Accept": "*/*",
                    "Accept-Encoding": "gzip, deflate, br",
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read()
                
                # 解压gzip
                if data.startswith(b'\x1f\x8b'):
                    import gzip
                    data = gzip.decompress(data)
                
                # 解析protobuf
                return self._parse_bilibili_protobuf(data)
                
        except Exception as e:
            logger.error(f"Failed to fetch danmaku segment {segment_index}: {e}")
            return []
    
    def _parse_bilibili_protobuf(self, data: bytes) -> List[Comment]:
        """
        解析B站弹幕protobuf格式
        
        B站使用简单的protobuf格式，包含elem列表
        每个elem包含：id, progress(时间), mode, fontsize, color, midHash, content, ctime, weight
        """
        comments = []
        
        try:
            # 使用简易方式解析（不依赖.proto文件）
            # B站弹幕proto格式相对固定，可以使用正则或简单解析
            
            # 方法1: 尝试使用bilibili-api-python或其他库
            # 方法2: 简易解析
            
            # 先尝试使用protobuf库解析
            try:
                from google.protobuf import descriptor_pb2
                # 尝试解析为通用的proto格式
                comments = self._parse_protobuf_simple(data)
                if comments:
                    return comments
            except Exception as e:
                logger.debug(f"Standard protobuf parse failed: {e}")
            
            # 备用：直接提取文本内容（bilibili的proto中content是明文UTF-8）
            comments = self._extract_text_from_protobuf(data)
            return comments
            
        except Exception as e:
            logger.error(f"Failed to parse protobuf: {e}")
            return []
    
    def _parse_protobuf_simple(self, data: bytes) -> List[Comment]:
        """
        简易protobuf解析器 - 专门处理B站弹幕格式
        """
        comments = []
        
        # B站 DmWebViewReply 格式的字段标签
        # 1: elems (DmElem数组)
        # DmElem包含: id(1), progress(2), mode(3), fontsize(4), color(5), midHash(6), content(7), ctime(8), weight(9)
        
        try:
            # 跳过消息头，查找elem数组
            # 通常是字段1 (0x0a = 1 << 3 | 2)，后面跟着长度
            idx = 0
            
            while idx < len(data):
                # 读取标签和类型
                if idx >= len(data):
                    break
                    
                tag = data[idx]
                idx += 1
                
                # 字段1 (elems)，类型2 (长度分隔)
                if tag == 0x0a:  # field 1, type 2
                    # 读取长度
                    length, idx = self._read_varint(data, idx)
                    if idx + length > len(data):
                        break
                    
                    elem_data = data[idx:idx + length]
                    idx += length
                    
                    # 解析elem
                    comment = self._parse_dm_elem(elem_data)
                    if comment and comment.text:
                        # 过滤无效弹幕
                        if self._is_valid_danmaku(comment.text):
                            comments.append(comment)
                            if len(comments) >= self.max_comments:
                                break
                else:
                    # 跳过其他字段
                    wire_type = tag & 0x07
                    if wire_type == 0:  # varint
                        _, idx = self._read_varint(data, idx)
                    elif wire_type == 2:  # length-delimited
                        length, idx = self._read_varint(data, idx)
                        idx += length
                    elif wire_type == 5:  # fixed32
                        idx += 4
                    elif wire_type == 1:  # fixed64
                        idx += 8
                    else:
                        break
            
            return comments
            
        except Exception as e:
            logger.debug(f"Simple protobuf parse failed: {e}")
            return []
    
    def _read_varint(self, data: bytes, idx: int) -> tuple:
        """读取protobuf varint编码的整数"""
        result = 0
        shift = 0
        while idx < len(data):
            byte = data[idx]
            idx += 1
            result |= (byte & 0x7f) << shift
            if not (byte & 0x80):
                break
            shift += 7
        return result, idx
    
    def _parse_dm_elem(self, data: bytes) -> Optional[Comment]:
        """解析单个弹幕elem"""
        content = None
        progress = None
        
        idx = 0
        while idx < len(data):
            if idx >= len(data):
                break
            
            tag = data[idx]
            idx += 1
            
            field_num = tag >> 3
            wire_type = tag & 0x07
            
            if wire_type == 0:  # varint
                value, idx = self._read_varint(data, idx)
                if field_num == 2:  # progress (时间)
                    progress = value
            elif wire_type == 2:  # length-delimited
                length, idx = self._read_varint(data, idx)
                if idx + length > len(data):
                    break
                field_data = data[idx:idx + length]
                idx += length
                
                if field_num == 7:  # content (弹幕内容)
                    try:
                        content = field_data.decode('utf-8')
                    except:
                        pass
            elif wire_type == 5:  # fixed32
                idx += 4
            elif wire_type == 1:  # fixed64
                idx += 8
            else:
                break
        
        if content:
            return Comment(text=content, timestamp=progress)
        return None
    
    def _extract_text_from_protobuf(self, data: bytes) -> List[Comment]:
        """
        备用方法：从protobuf数据中直接提取UTF-8文本
        B站的弹幕内容是以UTF-8编码存储的
        """
        comments = []
        
        # 查找所有看起来像UTF-8的字符串
        idx = 0
        while idx < len(data):
            # 查找长度字段（通常是0x0a = 字段1，类型2）
            if idx < len(data) - 1 and data[idx] == 0x0a:
                # 读取长度
                length_pos = idx + 1
                length, new_pos = self._read_varint(data, length_pos)
                
                if new_pos + length <= len(data) and 1 < length < 500:
                    elem_data = data[new_pos:new_pos + length]
                    
                    # 在elem中查找content字段（标签0x3a = 字段7，类型2）
                    content = self._find_content_in_elem(elem_data)
                    if content:
                        # 过滤无效弹幕
                        if self._is_valid_danmaku(content):
                            comments.append(Comment(text=content))
                            if len(comments) >= self.max_comments:
                                break
                
                idx = new_pos + length if new_pos + length > idx else idx + 1
            else:
                idx += 1
        
        return comments
    
    def _find_content_in_elem(self, elem_data: bytes) -> Optional[str]:
        """在elem数据中查找content字段"""
        idx = 0
        while idx < len(elem_data) - 1:
            # 字段7的标签：7 << 3 | 2 = 0x3a
            if elem_data[idx] == 0x3a:
                length_pos = idx + 1
                length, new_pos = self._read_varint(elem_data, length_pos)
                
                if new_pos + length <= len(elem_data) and 0 < length < 500:
                    try:
                        content = elem_data[new_pos:new_pos + length].decode('utf-8')
                        return content
                    except:
                        pass
                idx = new_pos + length if new_pos + length > idx else idx + 1
            else:
                idx += 1
        return None
    
    def _is_valid_danmaku(self, text: str) -> bool:
        """检查是否是有效的弹幕文本"""
        if not text:
            return False
        
        # 长度检查（1-150字符）
        text_len = len(text)
        if text_len < 1 or text_len > 150:
            return False
        
        # 过滤JSON数组格式（高级弹幕配置）
        if text.strip().startswith('[') and text.strip().endswith(']'):
            return False
        
        # 过滤包含HTML标签的
        if '<' in text and '>' in text:
            return False
        
        # 过滤纯方块字符（图形弹幕）
        block_chars = sum(1 for c in text if c == '█' or c == '■' or c == '□')
        if block_chars / text_len > 0.3:
            return False
        
        # 过滤包含过多转义序列的（如 /n）
        if text.count('/n') > 2 or text.count('\\n') > 2:
            return False
        
        # 过滤换行符过多的
        if text.count('\n') > 2:
            return False
        
        # 过滤包含大量数字和标点，但很少中文/英文的（可能是配置数据）
        letter_chars = sum(1 for c in text if c.isalpha() or '\u4e00' <= c <= '\u9fff')
        if letter_chars < 2 and text_len > 10:
            return False
        
        # 有效的弹幕应该主要是可打印字符
        printable_ratio = sum(1 for c in text if c.isprintable() or c.isspace()) / text_len
        if printable_ratio < 0.8:
            return False
        
        return True
    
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
