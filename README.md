# 分类小站 · 垃圾分类智能助手

面向普通居民的垃圾分类智能体：文字描述或拍照识别物品，结合本地知识库判断类别，给出投放前处理步骤和注意事项；支持语音提问、建议朗读，并通过 Function Calling 查询常见物品分类指南与分类规则。

## 已实现功能

- **文本多轮分类咨询**：流式回答，保留多轮上下文，先给分类结论，再给理由和投放步骤
- **图片物品识别**：上传物品照片，千问 VL 识别可见材质、状态和污染情况，文本模型输出分类建议
- **语音提问（ASR）**：录音上传，后端自动转换 WebM/Opus 为 16k 单声道 WAV，阿里云 Paraformer 转文字并回填输入框
- **建议朗读（TTS）**：阿里云 Sambert 合成语音播放，支持手动朗读与自动朗读开关
- **Function Calling**：按需查询本地常见物品指南、检索分类知识库
- **轻量 RAG**：分类规则按关键词召回后注入模型上下文
- **记录存档**：咨询/分类记录入库，前端查看历史；常见物品分类库支持增删改查

## 技术栈

Python 3.13 · FastAPI · SQLModel + PyMySQL（MySQL）· 阿里云百炼千问文本/VL · Paraformer ASR · Sambert TTS · imageio-ffmpeg 音频转码 · Jinja2 + 原生 HTML/CSS/JS

## 目录结构

```text
garbage-helper/
├── app/
│   ├── main.py              # FastAPI 入口、静态资源与健康检查
│   ├── config.py            # 密钥、模型名、数据库连接与模型客户端工厂
│   ├── database.py          # 引擎、会话工厂、建库建表
│   ├── models.py            # SQLModel 表定义
│   ├── schemas.py           # Pydantic 请求模型
│   ├── knowledge.py         # 分类知识库关键词召回
│   ├── tools.py             # Function Calling 工具声明与实现
│   ├── llm.py               # 千问 VL 识图封装
│   ├── audio.py             # ASR/TTS 封装
│   ├── routers/
│   │   ├── chat.py          # 文本多轮对话、工具调用循环、咨询入库
│   │   ├── vision.py        # 图片上传、VL 识别、分类记录入库
│   │   ├── audio.py         # ASR/TTS 接口
│   │   └── records.py       # 咨询记录与物品分类库 CRUD
│   ├── static/              # 前端脚本、样式、音频与上传文件
│   └── templates/index.html  # 分类主页
├── data/                    # 知识库与常见物品种子数据
├── scripts/init_data.py     # 初始化数据库与种子数据
├── docs/                    # SDD 规格、技术设计、任务清单、部署与 Git 说明
├── requirements.txt
├── .env.example
└── README.md
```

## 部署运行

### 1. 环境要求

- Windows 10/11 或 Linux/macOS
- Python 3.13
- MySQL 8.x，本机 `127.0.0.1:3306`
- Chrome / Edge（录音与语音播放需要现代浏览器）
- 无需单独安装系统 FFmpeg；`requirements.txt` 中的 `imageio-ffmpeg` 会提供录音转码所需的 FFmpeg 二进制

### 2. 安装依赖

在项目根目录打开终端：

```bash
python -m pip install -r requirements.txt
```

### 3. 配置环境变量

复制 `.env.example` 为 `.env`，填入真实配置：

```ini
Dashscope_API_Key=你的百炼Key
DeepSeek_API_Key=备用文本Key（未填百炼Key时兜底）

DB_USER=root
DB_PASSWORD=123456
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=garbage_helper
```

> `.env` 已被 `.gitignore` 忽略，不要提交真实 Key 或数据库密码。

### 4. 初始化数据库与种子数据

```bash
python scripts/init_data.py
```

首次运行会创建 `garbage_helper` 库和四张表，并写入 8 条分类知识、16 条常见物品指南；已有数据时不会重复写入。

### 5. 启动服务

```bash
python app/main.py --host 127.0.0.1 --port 8003
```

浏览器访问：<http://127.0.0.1:8003/>

健康检查：`GET /health`，返回 `status=ok` 且 `vision=true`、`audio=true` 表示识图与语音配置可用。

## 演示路径

1. **文本咨询**：输入物品名称或描述，查看流式分类结论与投放建议；
2. **拍照识别**：上传物品图片，查看识别信息、分类结果与朗读按钮；
3. **语音提问**：点击「语音提问」录音，停止后自动回填文字；
4. **建议朗读**：点击「朗读」或开启自动朗读收听语音；
5. **工具查询**：询问具体物品或分类规则，观察 Function Calling 返回本地指南；
6. **历史记录**：在侧栏查看过往咨询记录。

## 文档

- [规格说明书](docs/01-规格说明书.md)
- [技术设计文档](docs/02-技术设计文档.md)
- [任务拆解与实施跟踪](docs/03-任务拆解与实施跟踪.md)
- [部署文档](docs/04-部署文档.md)
- [Git 版本管理说明](docs/05-Git版本管理.md)

## 主要接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 分类主页 |
| GET | `/health` | 服务与模型可用性检查 |
| POST | `/stream` | 文本多轮咨询（流式） |
| POST | `/diagnose` | 图片物品识别与分类 |
| POST | `/asr` | 语音转文字 |
| POST | `/tts` | 文本合成语音 |
| GET | `/api/consults` | 咨询历史记录 |
| GET | `/api/items` | 常见物品分类列表 |
| POST/PUT/DELETE | `/api/items/{id}` | 物品分类维护 |
