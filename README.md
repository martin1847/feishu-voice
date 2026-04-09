# feishu-voice ｜ 🤖 飞书语音消息发送 SKILLS for OpenClaw

> 使用 Microsoft Edge TTS 生成语音，通过飞书 API 发送语音消息
> 不依赖三方服务API
> 不依赖本地计算，边缘小设备/路由器可以用（不依赖`Whisper`）

最佳场景：练习英语、粤语等
创作背景：钉钉语音消息目前是下载，不能直接听；微信暂不支持语音消息

## ✨ 功能

- 🎙️ **文本转语音** - edge-tts 生成语音
- 📱 **飞书消息** - 直接推送给用户
- 🌐 **多语音选择** - 支持多种语音风格
- 🔄 **自动格式转换** - MP3 → Opus 适配飞书
- 🤖 **自动路由** - 自动获取飞书会话接收者
- 🔐 **环境变量配置** - 凭证不过代码，更安全

![聊天demo](./chat_example.jpg)

## 📦 安装

```bash
# 1. 直接跟agent讲:
`帮我装一下这个skill https://github.com/martin1847/feishu-voice.git`
# 2. 克隆 skill 到你的 workspace/skills 目录
git clone https://github.com/martin1847/feishu-voice.git ~/.openclaw/workspace/skills
```

## 🔧 依赖

```bash
# Python 依赖
pip install requests requests_toolbelt edge-tts

# ffmpeg（macOS）
brew install ffmpeg

# ffmpeg（Linux）
sudo apt install ffmpeg
```

## 🚀 快速开始

### 1. 创建飞书应用（已有可跳过）

1. 打开 [飞书开放平台](https://open.feishu.cn/app) → 创建企业自建应用
2. 获取 **App ID** 和 **App Secret**
3. 配置权限：`im:message` → `im:message:send_as_bot`
4. 发布应用

可参考： https://copaw.agentscope.io/docs/channels#%E9%A3%9E%E4%B9%A6

### 2. 设置环境变量（已有可跳过）

```bash
# 或者写到 ~/.openclaw/.env 
export FEISHU_APP_ID="cli_xxxxxxxxxxxxxxxx"
export FEISHU_APP_SECRET="your_app_secret_here"
export FEISHU_VOICE="en-US-AriaNeural"  # 可选
```

### 3. 发送语音

```bash
# 命令行
python3 send_voice.py "Hello, this is a test voice message."

# 指定语音
python3 send_voice.py "Hello!" "en-GB-SoniaNeural"
```

## 🎤 可用语音

| 语音 ID | 特点 |
|---------|------|
| `en-US-AriaNeural` | 美音女声，专业新闻风 |
| `en-US-GuyNeural` | 美音男声，稳重商务 |
| `en-US-JennyNeural` | 美音女声，友好亲切 |
| `en-GB-SoniaNeural` | 英音女声，优雅正式 |
| `en-GB-RyanNeural` | 英音男声，沉稳 |
| `en-AU-NatashaNeural` | 澳音女声，轻松自然 |

查看全部：`edge-tts --list-voices | grep en`

## 📁 项目结构

```
feishu-voice/
├── README.md           # 本文档
├── SKILL.md            # OpenClaw/CoPaw skill 描述
└── send_voice.py       # 主程序
```

## ⚠️ 注意事项

- **凭证安全**：生产环境务必使用环境变量，不要将真实凭证提交 Git
- **音频长度**：建议单条不超过 60 秒（100 字左右）
- **opus 支持**：确保 ffmpeg 安装时包含 libopus 支持(默认)

## ❓ 常见问题

**Q: 提示"无法获取 receive_id"？**

> 确保 OpenClaw/CoPaw 正在运行，且有活跃的飞书会话。插件会扫描 session 文件夹来获取当前用户。

**Q: 提示权限错误？**

> 检查飞书应用权限：`im:message` 和 `im:message:send_as_bot` 必须开通。

**Q: 支持中文语音吗？**

> 当前版本基于 edge-tts，支持中文消息（包括粤语），理论上支持100多种语言/方言。

## 📜 License

MIT License

## 🤝 欢迎贡献

- 提交 Issue 报告问题或建议
- 提交 PR 修复 bug 或新增功能
- 完善文档、添加更多语音支持

---

Made with ❤️ for OpenClaw / CoPaw
