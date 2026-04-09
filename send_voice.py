#!/usr/bin/env python3
"""
飞书语音消息发送器 - feishu-voice skill
使用 edge-tts + 飞书 API 发送英文语音消息

接收者 ID 自动获取，无需配置
"""

import os
import sys
import json
import time
import glob
import requests
from requests_toolbelt import MultipartEncoder
import mimetypes
import subprocess


# CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
TEMP_DIR = "/tmp/feishu_voice"
BASE_URL = "https://open.feishu.cn/open-apis"

# CoPaw 和 OpenClaw 的工作目录
# CoPaw: ~/.copaw/ (云服务)
# OpenClaw: ~/.openclaw/ (开源版)
def get_workspace_dir():
    """获取工作目录，兼容 CoPaw 和 OpenClaw"""
    # 1. 环境变量优先
    for env in [ "OPENCLAW_WORKSPACE", "WORKSPACE_DIR","COPAW_WORKSPACE"]:
        val = os.environ.get(env)
        if val:
            return val
    
    # 2. OpenClaw 路径
    openclaw = os.path.expanduser("~/.openclaw")
    if os.path.exists(openclaw):
        return openclaw
    
    # 3. CoPaw 路径
    copaw = os.path.expanduser("~/.copaw")
    if os.path.exists(copaw):
        return copaw
    
    # 4. 默认 openclaw
    return openclaw

WORKSPACE_DIR = get_workspace_dir()


def load_config():
    """加载配置（环境变量优先）"""
    config = {}
    
    # 环境变量
    env_mappings = {
        "feishu_app_id": "FEISHU_APP_ID",
        "feishu_app_secret": "FEISHU_APP_SECRET",
        "receive_id_type": "FEISHU_RECEIVE_TYPE",
        "default_voice": "FEISHU_VOICE",
    }
    
    for key, env_var in env_mappings.items():
        value = os.environ.get(env_var)
        if value:
            config[key] = value
    
    # # config.json（不含 receive_id）
    # if os.path.exists(CONFIG_PATH):
    #     with open(CONFIG_PATH, 'r') as f:
    #         for k, v in json.load(f).items():
    #             if k != "receive_id":
    #                 config[k] = v
    
    config.setdefault("receive_id_type", "open_id")
    config.setdefault("default_voice", "en-US-AriaNeural")
    
    # 验证必需参数
    required = ["feishu_app_id", "feishu_app_secret"]
    missing = [k for k in required if k not in config]
    if missing:
        raise Exception(
            f"缺少必需配置: {missing}\n"
            f"请设置: FEISHU_APP_ID, FEISHU_APP_SECRET"
        )
    
    return config


def auto_get_receive_id():
    """
    自动从 CoPaw/OpenClaw 飞书会话中获取 receive_id
    
    支持的工作目录:
    - CoPaw: ~/.copaw/
    - OpenClaw: ~/.openclaw/
    """
    # 1. 环境变量（优先级最高）
    rid = os.environ.get("FEISHU_RECEIVE_ID")
    if rid:
        return rid, "open_id"
    
    # 2. 从平台的 feishu_receive_ids.json 获取（最可靠）
    receive_ids_file = os.path.join(WORKSPACE_DIR, "feishu_receive_ids.json")
    if os.path.exists(receive_ids_file):
        try:
            with open(receive_ids_file, 'r') as f:
                data = json.load(f)
            
            # 尝试从 session_id 获取
            for env in ["COPAW_SESSION_ID", "SESSION_ID", "OPENCLAW_SESSION_ID"]:
                sid = os.environ.get(env)
                if sid and sid in data:
                    info = data[sid]
                    if isinstance(info, list) and len(info) >= 2:
                        return info[1], info[0]
            
            # 获取最新的一个
            if data:
                latest_key = list(data.keys())[-1]
                info = data[latest_key]
                if isinstance(info, list) and len(info) >= 2:
                    return info[1], info[0]
        except:
            pass
    
    # 3. 从 session 文件名/内容获取
    try:
        sessions = glob.glob(f"{WORKSPACE_DIR}/**/sessions/*.json", recursive=True)
        sessions.sort(key=os.path.getmtime, reverse=True)
        
        for sf in sessions[:5]:
            # 从文件名提取 (格式: ou_xxx_sessionid.json)
            basename = os.path.basename(sf)
            if basename.startswith("ou_"):
                parts = basename.split("_")
                if len(parts) >= 2:
                    return f"ou_{parts[1]}", "open_id"
            
            # 从文件内容提取
            try:
                with open(sf, 'r') as f:
                    s = json.load(f)
                # 检查 channel
                if s.get("channel") == "feishu":
                    uid = s.get("user_id") or s.get("open_id")
                    if uid and uid.startswith("ou_"):
                        return uid, "open_id"
                # 检查 agent.last_dispatch
                dispatch = s.get("agent", {}).get("last_dispatch", {})
                if dispatch.get("channel") == "feishu":
                    uid = dispatch.get("user_id")
                    if uid and uid.startswith("ou_"):
                        return uid, "open_id"
            except:
                continue
    except:
        pass
    
    return None, None


class FeishuVoiceSender:
    def __init__(self, config=None):
        if config is None:
            config = load_config()
        
        self.app_id = config["feishu_app_id"]
        self.app_secret = config["feishu_app_secret"]
        self.receive_id_type = config.get("receive_id_type", "open_id")
        self.default_voice = config.get("default_voice", "en-US-AriaNeural")
        self.access_token = None
        self._receive_id = None
    
    @property
    def receive_id(self):
        """懒加载获取 receive_id"""
        if self._receive_id:
            return self._receive_id
        
        rid, rid_type = auto_get_receive_id()
        if rid:
            self._receive_id = rid
            if rid_type:
                self.receive_id_type = rid_type
            return rid
        
        return None
    
    def get_access_token(self):
        """获取 tenant_access_token"""
        url = f"{BASE_URL}/auth/v3/tenant_access_token/internal"
        resp = requests.post(url, json={
            "app_id": self.app_id,
            "app_secret": self.app_secret
        })
        result = resp.json()
        if result.get("code") != 0:
            raise Exception(f"获取 access_token 失败: {result.get('msg')}")
        self.access_token = result.get("tenant_access_token")
        return self.access_token
    
    def upload_file(self, file_path, file_type="opus"):
        """上传文件到飞书"""
        if not self.access_token:
            self.get_access_token()
        
        url = f"{BASE_URL}/im/v1/files"
        
        with open(file_path, 'rb') as f:
            file_content = f.read()
        
        mime_type = mimetypes.guess_type(file_path)[0] or 'audio/opus'
        
        encoder = MultipartEncoder(
            fields={
                'file_type': file_type,
                'file_name': os.path.basename(file_path),
                'file': (os.path.basename(file_path), file_content, mime_type)
            }
        )
        
        resp = requests.post(url, data=encoder, headers={
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': encoder.content_type
        })
        
        result = resp.json()
        if result.get("code") != 0:
            raise Exception(f"上传文件失败: {result.get('msg')}")
        
        return result.get("data", {}).get("file_key")
    
    def send_audio_message(self, file_key, receive_id=None):
        """发送语音消息"""
        if not self.access_token:
            self.get_access_token()
        
        rid = receive_id or self.receive_id
        if not rid:
            raise Exception("无法获取 receive_id，请确保有飞书会话活动")
        
        url = f"{BASE_URL}/im/v1/messages?receive_id_type={self.receive_id_type}"
        
        resp = requests.post(url, json={
            "receive_id": rid,
            "msg_type": "audio",
            "content": json.dumps({"file_key": file_key})
        }, headers={
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        })
        
        return resp.json()
    
    def send_voice(self, text, voice=None, receive_id=None):
        """发送语音消息"""
        voice = voice or self.default_voice
        rid = receive_id or self.receive_id
        
        if not rid:
            raise Exception("无法获取 receive_id，请确保有飞书会话活动")
        
        os.makedirs(TEMP_DIR, exist_ok=True)
        timestamp = int(time.time() * 1000)
        audio_path = os.path.join(TEMP_DIR, f"voice_{timestamp}.mp3")
        
        print(f"🎙️ 生成语音: {text[:50]}...")
        
        # edge-tts 生成音频
        result = subprocess.run([
            "edge-tts", "-t", text, "-v", voice,
            "--write-media", audio_path
        ], capture_output=True, text=True)
        
        if result.returncode != 0:
            raise Exception(f"edge-tts 失败: {result.stderr}")
        
        # ffmpeg 转换为 opus
        opus_path = audio_path.replace(".mp3", ".opus")
        try:
            subprocess.run([
                "ffmpeg", "-y", "-i", audio_path,
                "-acodec", "libopus", "-b:a", "128k", opus_path
            ], capture_output=True, check=True)
            upload_file = opus_path
            file_type = "opus"
        except:
            upload_file = audio_path
            file_type = "mp3"
        
        print("📤 上传中...")
        file_key = self.upload_file(upload_file, file_type)
        
        print("📨 发送中...")
        result = self.send_audio_message(file_key, rid)
        
        # 清理
        for f in [audio_path, opus_path]:
            try:
                os.remove(f)
            except:
                pass
        
        return result


def main():
    default_msg = "Hello! This is your voice message from your marketing assistant."
    
    text = sys.argv[1] if len(sys.argv) > 1 else default_msg
    voice = sys.argv[2] if len(sys.argv) > 2 else None
    
    config = load_config()
    sender = FeishuVoiceSender(config)
    
    print("=" * 50)
    print("🎙️ 飞书语音消息发送器")
    print("=" * 50)
    print(f"内容: {text}")
    print(f"语音: {voice or config['default_voice']}")
    print(f"接收者: {sender.receive_id or '(自动获取中...)'}")
    print()
    
    try:
        rid_info = f", receive_id: {sender.receive_id}" if sender.receive_id else ""
        print(f"✅ 配置: app_id={sender.app_id[:15]}...{rid_info}")
        
        result = sender.send_voice(text, voice)
        
        if result.get("code") == 0:
            print()
            print("=" * 50)
            print("✅ 发送成功!")
            print("=" * 50)
        else:
            print(f"❌ 发送失败: {result.get('msg')}")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()