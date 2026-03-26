# Video Quick Reader / 视频快速阅读

**将长视频转写为文字，配合 AI 生成结构化分析报告。**

支持 B站弹幕提取、本地/在线视频、GPU 加速转写。无需付费 API，纯本地运行。

---

## 核心流程

```
视频URL/文件
    ├── 音频提取（yt-dlp / ffmpeg）
    ├── 语音转写（Qwen3-ASR → 本地 Whisper 回退）
    └── 弹幕/评论提取（B站弹幕 / YouTube评论）
            ↓
      转写原文 + 弹幕
            ↓
      喂给 AI（ChatGPT / Claude / MiniMax...）生成报告
```

---

## 功能特性

- 🎬 **多平台支持**：B站、YouTube 等在线视频 URL
- 📁 **本地文件**：支持 mp4 / mkv / avi 等格式
- 💬 **弹幕提取**：自动提取 B站弹幕（BVID）、YouTube 评论
- 🎙️ **语音转写**：Qwen3-ASR（默认，FunASR）→ 本地 Whisper 回退，GPU 加速
- ⚡ **零 API 费用**：转写完全本地，无需调用任何付费 ASR API
- 🔁 **自动回退**：Qwen3-ASR 不可用时自动切换本地 Whisper

---

## 硬件要求

| 配置 | 要求 |
|------|------|
| GPU | NVIDIA GPU（CUDA），推荐 RTX 4090，4GB+ 显存 |
| 内存 | 8GB+ |
| 存储 | 10GB+（含模型） |
| 系统 | Linux / macOS / WSL2 |

**CPU 模式下 Whisper 仍可运行**，速度约为 GPU 的 1/10。

---

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt

# 系统依赖
sudo apt install ffmpeg    # Ubuntu/Debian
brew install ffmpeg        # macOS
```

### 2. 安装 Qwen3-ASR 服务（推荐）

```bash
# 克隆并启动 ASR 服务
git clone https://github.com/your-repo/qwen3-asr-service.git
cd qwen3-asr-service
pip install -r requirements.txt
bash start_service.sh
```

服务默认地址：`http://localhost:8002`

### 3. 运行转写

```bash
# B站视频（自动提取音频 + 转写 + 弹幕）
python scripts/video_reader.py "https://www.bilibili.com/video/BV1ETs8z4EPR/"

# YouTube 视频
python scripts/video_reader.py "https://www.youtube.com/watch?v=xxxxxx"

# 本地文件
python scripts/video_reader.py "/path/to/video.mp4"
```

输出示例：

```
📥 提取音频中...
✅ 音频已提取: temp/421ea357d89a.mp3
🎤 转写中（使用 GPU）...
✅ 转写完成: 7499 字
💬 提取弹幕中...
✅ 弹幕已提取: 58 条

============================================================
【转写内容】
============================================================
[转写全文...]

============================================================
【弹幕/评论内容】
============================================================
[弹幕列表...]
```

### 4. 将转写结果喂给 AI 生成报告

将【转写内容】和【弹幕内容】复制粘贴到你喜欢的 AI 对话里：

> 请分析以下视频转写内容，参考弹幕反应，生成一份结构化报告，包括：核心内容摘要、观众热门话题（3-5个）、精选弹幕、优缺点评价、适合人群。

---

## 详细配置

### 语音转写模式

通过 `WHISPER_MODE` 环境变量选择：

| 模式 | 说明 | 速度 | 费用 |
|------|------|------|------|
| `qwen`（默认）| Qwen3-ASR FastAPI 服务 | ~10x GPU | 免费 |
| `local` | 本地 Whisper 模型 | ~10x GPU（RTX）| 免费 |
| `api` | OpenAI Whisper API | 取决于 API | 付费 |

**Qwen3-ASR 部署**：

```bash
# 安装 qwen3-asr-service（基于 FunASR）
git clone https://github.com/your-repo/qwen3-asr-service.git
cd qwen3-asr-service
pip install -r requirements.txt
bash start_service.sh

# 可选：自定义服务地址
export QWEN_ASR_BASE_URL=http://localhost:8002
```

**本地 Whisper**（当 Qwen3-ASR 不可用时回退）：

```bash
pip install openai-whisper torch
# 首次运行自动下载模型（约 139MB，base 模型）
```

### 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `WHISPER_MODE` | `qwen` | 转写模式：`qwen` / `local` / `api` |
| `QWEN_ASR_BASE_URL` | `http://localhost:8002` | Qwen3-ASR 服务地址 |
| `WHISPER_MODEL_SIZE` | `base` | Whisper 模型：`base` / `small` / `medium` |
| `WHISPER_API_KEY` | — | OpenAI Whisper API Key（仅 api 模式）|

### 作为 Python 模块使用

```python
from video_reader_mcp import VideoReaderMCP

mcp = VideoReaderMCP(whisper_mode="qwen")

# 提取音频路径
audio_path = mcp.audio_extractor.extract_from_url("https://...")

# 转写
transcript = mcp.whisper.transcribe(audio_path)
print(f"转写完成: {len(transcript)} 字")

# 弹幕
_, comments = mcp.comment_extractor.extract("https://...")
弹幕列表 = "\n".join([c.text for c in comments])

# 清理
mcp.audio_extractor.cleanup(audio_path)
```

---

## 项目结构

```
video-reader/
├── src/
│   ├── __init__.py                 # VideoReaderMCP 主类
│   ├── config.py                   # 配置管理
│   ├── extractor/
│   │   ├── audio_extractor.py      # 音频提取（yt-dlp + ffmpeg）
│   │   └── comment_extractor.py   # 弹幕/评论提取
│   ├── transcription/
│   │   └── whisper_client.py       # 语音转写（Qwen3-ASR + Whisper）
│   ├── analyzer/
│   │   └── llm_analyzer.py         # AI 分析（可选，未在默认流程中使用）
│   └── output/
│       └── report_generator.py     # 报告生成
├── scripts/
│   └── video_reader.py             # CLI 入口（转写模式）
├── tests/
├── requirements.txt
└── README.md
```

---

## 工作流程说明

### 为什么转写后不由程序自动生成报告？

生成报告需要调用 LLM API（MiniMax / OpenAI / Claude 等），涉及：
- API 费用
- 需配置有效的 API Key
- 不同用户使用的 AI 服务不同

因此本项目**专注于转写**，将原始内容输出，由你在自己的 AI 对话中生成报告，获得更大灵活性。

---

## 性能参考

| 视频时长 | Qwen3-ASR（GPU）| 本地 Whisper RTX 4090 |
|---------|-----------------|----------------------|
| 20 分钟 | ~30 秒 | ~5 秒 |
| 2.5 小时 | ~3 分钟 | ~5 分钟 |
| 7 小时 | ~10 分钟 | ~15 分钟 |

---

## License

MIT
