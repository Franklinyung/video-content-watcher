# Video Quick Reader MCP / 视频快速阅读MCP

[English](#english) | [中文](#中文)

---

# English

## Overview

**Video Quick Reader MCP** is a tool that extracts core content from long videos and generates structured analysis reports, helping you quickly assess video value.

## Features

- 🎬 **Multi-platform Support**: YouTube, Bilibili, and other online video URLs
- 📁 **Local Files**: Supports mp4, avi, mkv and other formats
- 💬 **Comment/Danmaku Extraction**: Auto-extracts Bilibili danmaku (弹幕) and YouTube comments
- 🎙️ **Speech-to-Text**: Supports Whisper API or local model
- 🤖 **AI Analysis**: Supports MiniMax or OpenAI API, now integrates viewer comments for richer insights
- 📝 **Structured Report**: Generates Markdown format analysis report with hot topics and popular comments

## Hardware Requirements

### Minimum Requirements / 最低配置
| Component | Requirement |
|-----------|-------------|
| **CPU** | 2 cores |
| **RAM** | 4 GB |
| **Storage** | 2 GB free space |
| **Network** | Stable internet connection (for online videos) |

### Recommended Requirements / 推荐配置
| Component | Requirement |
|-----------|-------------|
| **CPU** | 4+ cores |
| **RAM** | 8+ GB |
| **Storage** | 10 GB free space (for models) |
| **Network** | 10 Mbps+ stable connection |

### GPU Support (Optional) / GPU支持（可选）
- **NVIDIA GPU**: CUDA 11.8+ with 4GB+ VRAM
- Used for accelerated video processing with yt-dlp
- Local Whisper inference runs faster with GPU

## Software Requirements

### Operating System / 操作系统
- ✅ **Linux** (Ubuntu 20.04+, Debian 11+)
- ✅ **macOS** (10.15+)
- ✅ **Windows** (10/11 with WSL2)

### Runtime / 运行环境
- **Python**: 3.10 or higher
- **Node.js**: 18+ (for some yt-dlp features)

### Dependencies / 依赖

#### Python Packages
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install openai>=1.0.0 yt-dlp>=2024.0.0 python-dotenv>=1.0.0
pip install openai-whisper  # For local Whisper mode
```

#### System Packages / 系统包
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (WSL2)
sudo apt install ffmpeg
```

### External Services / 外部服务

#### LLM API (Choose one) / LLM API（二选一）
| Provider | Model | Signup |
|----------|-------|--------|
| **MiniMax** | MiniMax-Text-01, M2.7 | https://platform.minimax.chat |
| **OpenAI** | GPT-4, GPT-4o-mini | https://platform.openai.com |

#### Whisper Mode Options / Whisper模式选项

**Option A: API Mode (Default) / API模式（默认）**
- Requires: OpenAI API key
- No local compute needed
- Cost: Pay per minute of audio

**Option B: Local Mode / 本地模式**
- Requires: `openai-whisper` package
- Downloads model automatically (~139MB for base model)
- Free to use, no API cost

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd video-reader-mcp

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Install system packages
# Ubuntu/Debian:
sudo apt install ffmpeg

# macOS:
brew install ffmpeg
```

## Configuration

### Option 1: Environment Variables (Recommended for CI/CD)

```bash
# Required / 必需
export MINIMAX_API_KEY="your-api-key"
export WHISPER_API_KEY="your-whisper-api-key"  # Only if WHISPER_MODE=api

# Optional / 可选
export LLM_BASE_URL="https://api.minimaxi.com/v1"
export LLM_MODEL="MiniMax-M2.7"
export WHISPER_MODE="api"  # "api" or "local"
```

### Option 2: .env File (Recommended for local development)

Create a `.env` file in the project root. Two ways to configure API keys:

```bash
# Way A: Reference system environment variable (no key in file)
# Copy .env.example to .env and fill in the ${VAR} placeholders
MINIMAX_API_KEY=${MINIMAX_API_KEY}
WHISPER_API_KEY=${WHISPER_API_KEY}

# Way B: Direct value (for collaborators who want a quick setup)
# MINIMAX_API_KEY=sk-xxxxxxxxxxxxxxxx
# WHISPER_API_KEY=sk-xxxxxxxxxxxxxxxx

# Optional / 可选
LLM_BASE_URL=https://api.minimaxi.com/v1
LLM_MODEL=MiniMax-M2.7
WHISPER_MODE=api
```

> ⚠️ **Security Note**: If using `.env`, make sure it's in `.gitignore` and never commit API keys to version control.

## Quick Start

```python
from video_reader_mcp import VideoReaderMCP

# Initialize with local Whisper
mcp = VideoReaderMCP(whisper_mode="local")

# Process video URL (auto-extracts danmaku/comments)
result = mcp.process_url("https://www.bilibili.com/video/BV1xx411c7mD")
print(result["report"])

# Disable comment extraction
result = mcp.process_url("VIDEO_URL", extract_comments=False)

# Process local file
result = mcp.process_file("/path/to/video.mp4")
print(result["report"])
```

### Sample Output with Comments

```markdown
# 视频内容分析报告

> 生成时间: 2024-01-15 10:30

## 基本信息

- **来源**: https://www.bilibili.com/video/BVxxxxx
- **转写长度**: 12,345 字符
- **B站弹幕**: 100 条 🎉

## 核心内容摘要

这是一个央视农业频道的纪录片，讲述河南收割机手夫妻的故事...

## 🔥 观众热门话题

- 国产农机 vs 进口农机的优劣对比
- 农村彩礼和结婚压力问题
- 收割机手的工作辛苦程度

## 🎉 热门弹幕

- "国产农机加油啊"
- "这就是生活"
- "人民万岁"
- "泪目了"
- "路政赔钱"

## 关键要点
...
```

## Project Structure

```
video_reader_mcp/
├── src/
│   ├── __init__.py              # Main entry
│   ├── config.py                # Configuration
│   ├── extractor/
│   │   ├── audio_extractor.py   # Audio extraction
│   │   └── comment_extractor.py # Comment/danmaku extraction ⭐ NEW
│   ├── transcription/
│   │   └── whisper_client.py    # Speech-to-text
│   ├── analyzer/
│   │   └── llm_analyzer.py     # AI analysis (with comment support)
│   └── output/
│       └── report_generator.py  # Report generation (with hot topics)
├── tests/
├── .env                         # Environment variables (DO NOT COMMIT)
├── .env.example                  # Example .env template
├── requirements.txt
└── README.md
```

## Troubleshooting

### Common Issues

1. **"No module named 'video_reader_mcp'"**
   ```bash
   export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
   ```

2. **"ffmpeg not found"**
   ```bash
   # Ubuntu/Debian
   sudo apt install ffmpeg
   
   # macOS
   brew install ffmpeg
   ```

3. **Whisper download slow**
   - First run downloads ~139MB model
   - Use a stable network connection

4. **API errors**
   - Check API key validity
   - Check API quota/balance
   - Verify base URL is correct

5. **"MINIMAX_API_KEY is required"**
   - Make sure the environment variable is set: `echo $MINIMAX_API_KEY`
   - Or create a `.env` file with the key

## License

MIT

---

# 中文

## 概述

**视频快速阅读MCP** 是一款将长视频快速提取核心内容、生成结构化分析报告的工具，帮助您快速判断视频价值。

## 功能特性

- 🎬 **多平台支持**: YouTube、B站等在线视频URL
- 📁 **本地文件**: 支持 mp4, avi, mkv 等格式
- 💬 **弹幕/评论提取**: 自动提取B站弹幕和YouTube评论
- 🎙️ **语音转写**: 支持 Whisper API 或本地模型
- 🤖 **AI分析**: 支持 MiniMax 或 OpenAI API，结合观众评论生成更丰富分析
- 📝 **结构化报告**: 生成 Markdown 格式分析报告，包含观众热门话题和精选评论

## 硬件要求

### 最低配置
| 组件 | 要求 |
|------|------|
| **CPU** | 2核 |
| **内存** | 4 GB |
| **存储** | 2 GB 可用空间 |
| **网络** | 稳定网络连接（处理在线视频时） |

### 推荐配置
| 组件 | 要求 |
|------|------|
| **CPU** | 4核以上 |
| **内存** | 8 GB以上 |
| **存储** | 10 GB以上（用于存储模型） |
| **网络** | 10 Mbps以上稳定连接 |

### GPU支持（可选）
- **NVIDIA显卡**: CUDA 11.8+ ，4GB+显存
- 用于加速yt-dlp视频处理
- 本地Whisper推理在GPU上运行更快

## 软件要求

### 操作系统
- ✅ **Linux** (Ubuntu 20.04+, Debian 11+)
- ✅ **macOS** (10.15+)
- ✅ **Windows** (10/11 + WSL2)

### 运行环境
- **Python**: 3.10 或更高版本
- **Node.js**: 18+ (部分yt-dlp功能需要)

### 依赖

#### Python包
```bash
pip install -r requirements.txt
```

或手动安装：
```bash
pip install openai>=1.0.0 yt-dlp>=2024.0.0 python-dotenv>=1.0.0
pip install openai-whisper  # 本地Whisper模式
```

#### 系统包
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows (WSL2)
sudo apt install ffmpeg
```

### 外部服务

#### LLM API（二选一）
| 提供商 | 模型 | 注册地址 |
|--------|------|----------|
| **MiniMax** | MiniMax-Text-01, M2.7 | https://platform.minimax.chat |
| **OpenAI** | GPT-4, GPT-4o-mini | https://platform.openai.com |

#### Whisper模式选项

**模式A: API模式（默认）**
- 需要：OpenAI API key
- 无需本地算力
- 费用：按音频时长计费

**模式B: 本地模式**
- 需要：`openai-whisper` 包
- 自动下载模型（约139MB）
- 免费使用，无API费用

## 安装

```bash
# 克隆仓库
git clone <仓库URL>
cd video-reader-mcp

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 安装系统包
# Ubuntu/Debian:
sudo apt install ffmpeg

# macOS:
brew install ffmpeg
```

## 配置

### 方式一：环境变量（推荐用于 CI/CD）

```bash
# 必需
export MINIMAX_API_KEY="your-api-key"
export WHISPER_API_KEY="your-whisper-api-key"  # 仅 WHISPER_MODE=api 时需要

# 可选
export LLM_BASE_URL="https://api.minimaxi.com/v1"
export LLM_MODEL="MiniMax-M2.7"
export WHISPER_MODE="api"  # "api" 或 "local"
```

### 方式二：.env 文件（推荐用于本地开发）

在项目根目录创建 `.env` 文件。支持两种配置方式：

```bash
# 方式A：引用系统环境变量（文件中不存储真实key）
MINIMAX_API_KEY=${MINIMAX_API_KEY}
WHISPER_API_KEY=${WHISPER_API_KEY}

# 方式B：直接填写真实key（其他开发者快速上手用）
# MINIMAX_API_KEY=sk-xxxxxxxxxxxxxxxx
# WHISPER_API_KEY=sk-xxxxxxxxxxxxxxxx

# 可选配置
LLM_BASE_URL=https://api.minimaxi.com/v1
LLM_MODEL=MiniMax-M2.7
WHISPER_MODE=api
```

> ⚠️ **安全提示**：如果使用 `.env` 文件，请确保将其加入 `.gitignore`，**不要将 API Key 提交到版本控制系统**。

## 快速开始

```python
from video_reader_mcp import VideoReaderMCP

# 使用本地Whisper初始化
mcp = VideoReaderMCP(whisper_mode="local")

# 处理视频URL（自动提取弹幕/评论）
result = mcp.process_url("https://www.bilibili.com/video/BV1xx411c7mD")
print(result["report"])

# 禁用评论提取
result = mcp.process_url("VIDEO_URL", extract_comments=False)

# 处理本地文件
result = mcp.process_file("/path/to/video.mp4")
print(result["report"])
```

### 带弹幕/评论的示例输出

```markdown
# 视频内容分析报告

> 生成时间: 2024-01-15 10:30

## 基本信息

- **来源**: https://www.bilibili.com/video/BVxxxxx
- **转写长度**: 12,345 字符
- **B站弹幕**: 100 条 🎉

## 核心内容摘要

这是一个央视农业频道的纪录片，讲述河南收割机手夫妻的故事...

## 🔥 观众热门话题

- 国产农机 vs 进口农机的优劣对比
- 农村彩礼和结婚压力问题
- 收割机手的工作辛苦程度

## 🎉 热门弹幕

- "国产农机加油啊"
- "这就是生活"
- "人民万岁"
- "泪目了"
- "路政赔钱"

## 关键要点
...
```

## 项目结构

```
video_reader_mcp/
├── src/
│   ├── __init__.py              # 主入口
│   ├── config.py                # 配置管理
│   ├── extractor/
│   │   ├── audio_extractor.py   # 音视频提取
│   │   └── comment_extractor.py # 弹幕/评论提取 ⭐ 新增
│   ├── transcription/
│   │   └── whisper_client.py    # 语音转写
│   ├── analyzer/
│   │   └── llm_analyzer.py     # AI分析（支持弹幕/评论）
│   └── output/
│       └── report_generator.py  # 报告生成（含热门话题）
├── tests/
├── .env                         # 环境变量（不要提交到git）
├── .env.example                  # .env 示例模板
├── requirements.txt
└── README.md
```

## 常见问题

1. **"No module named 'video_reader_mcp'"**
   ```bash
   export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
   ```

2. **"ffmpeg not found"**
   ```bash
   # Ubuntu/Debian
   sudo apt install ffmpeg
   
   # macOS
   brew install ffmpeg
   ```

3. **Whisper下载慢**
   - 首次运行需要下载约139MB模型
   - 建议使用稳定网络连接

4. **API错误**
   - 检查API key有效性
   - 检查API配额/余额
   - 确认base URL正确

5. **"MINIMAX_API_KEY is required"**
   - 确认环境变量已设置：`echo $MINIMAX_API_KEY`
   - 或创建包含 key 的 `.env` 文件

## License

MIT
