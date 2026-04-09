# feishu-voice

> 使用 Microsoft Edge TTS 生成英文语音，通过飞书 API 发送语音消息给用户

## 功能触发

当用户说"发语音消息"、"发条英文语音"、"send voice message"时调用此 skill。

## 环境变量

```bash
export FEISHU_APP_ID="cli_xxxxxxxxxxxxxxxx"
export FEISHU_APP_SECRET="your_app_secret_here"
export FEISHU_VOICE="en-US-AriaNeural"  # 可选
```

## 使用方式

```bash
# 基本用法
python3 skills/feishu-voice/send_voice.py "Hello, how are you today?"

# 指定语音风格
python3 skills/feishu-voice/send_voice.py "Hello!" "en-US-GuyNeural"
```

## 可用英文语音

| 语音 ID | 风格 |
|---------|------|
| `en-US-AriaNeural` | 美音女声，专业新闻风 |
| `en-US-GuyNeural` | 美音男声，稳重 |
| `en-US-JennyNeural` | 美音女声，友好亲切 |
| `en-GB-SoniaNeural` | 英音女声，优雅 |
| `en-GB-RyanNeural` | 英音男声 |
| `en-AU-NatashaNeural` | 澳音女声 |

完整语音列表：`edge-tts --list-voices | grep en`

## 工作原理

1. `edge-tts` 生成 MP3 音频
2. `ffmpeg` 转换为 opus 格式（飞书推荐）
3. 飞书 API 上传文件获取 file_key
4. 飞书 API 发送 audio 类型消息

## 依赖

- Python 3.8+
- `edge-tts`（pip install edge-tts）
- `requests_toolbelt`（pip install requests_toolbelt）
- `ffmpeg`（需支持 libopus）
