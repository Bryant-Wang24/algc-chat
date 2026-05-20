import os
import time
from pathlib import Path

from dotenv import load_dotenv

# 固定从 rag_llm_server/.env 加载，不依赖启动目录
_ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(_ENV_FILE)


def _env(key: str, *, fallback: str | None = None) -> str | None:
    val = os.getenv(key, fallback)
    if val is not None:
        val = val.strip()
    return val or None


class Config:
    """所有配置仅从 rag_llm_server/.env 读取（该文件已加入 .gitignore，勿提交）。"""

    # --- 火山 OpenAPI ---
    VOLC_AK = _env("VOLC_ACCESS_KEY")
    VOLC_SK = _env("VOLC_SECRET_KEY")

    # --- 方舟 LLM ---
    ARK_ENDPOINT_ID = _env("ARK_ENDPOINT_ID")
    ARK_API_KEY = _env("ARK_API_KEY")

    # --- RTC ---
    RTC_APP_ID = _env("RTC_APP_ID")
    RTC_TOKEN = _env("RTC_TOKEN") or _env("RTC_APP_KEY")  # 兼容旧变量名
    RTC_APP_SECRET = _env("RTC_APP_SECRET")
    RTC_ROOM_ID = _env("RTC_ROOM_ID")
    RTC_USER_ID = _env("RTC_USER_ID")
    RTC_TASK_ID = _env("RTC_TASK_ID")
    RTC_BOT_USER_ID = _env("RTC_BOT_USER_ID")

    # --- 语音 ASR / TTS ---
    SPEECH_APP_ID = _env("SPEECH_APP_ID")
    SPEECH_ASR_CLUSTER = _env("SPEECH_ASR_CLUSTER")
    SPEECH_TTS_CLUSTER = _env("SPEECH_TTS_CLUSTER")
    TTS_VOICE_TYPE = _env("TTS_VOICE_TYPE")

    # --- 场景 ---
    SCENE_ID = _env("SCENE_ID")
    SCENE_NAME = _env("SCENE_NAME")
    SCENE_ICON = _env("SCENE_ICON")
    WELCOME_MESSAGE = _env("WELCOME_MESSAGE")

    # --- CustomLLM 公网回调 ---
    SERVER_URL = (_env("SERVER_URL") or "").rstrip("/")

    # --- 知识库 RAG（可选）---
    KB_COLLECTION_NAME = _env("KB_COLLECTION_NAME")
    KB_PROJECT_NAME = _env("KB_PROJECT_NAME")
    VOLC_ACCOUNT_ID = _env("VOLC_ACCOUNT_ID")

    def get_rtc_token(self, room_id: str | None = None, user_id: str | None = None) -> str:
        room_id = room_id or self.RTC_ROOM_ID
        user_id = user_id or self.RTC_USER_ID

        if self.RTC_TOKEN and str(self.RTC_TOKEN).startswith("001"):
            return self.RTC_TOKEN

        if not self.RTC_APP_SECRET:
            raise ValueError(
                "请在 .env 配置 RTC_TOKEN（001 开头）或 RTC_APP_SECRET（控制台 AppKey）"
            )

        from services.token_build import AccessToken, PRIVILEGES

        builder = AccessToken(
            self.RTC_APP_ID, self.RTC_APP_SECRET, room_id, user_id
        )
        builder.add_privilege(PRIVILEGES["PrivSubscribeStream"], 0)
        builder.add_privilege(PRIVILEGES["PrivPublishStream"], 0)
        builder.expire_time(int(time.time()) + 3600 * 24)
        return builder.serialize()

    def voice_chat_stop_body(self) -> dict:
        return {
            "AppId": self.RTC_APP_ID,
            "RoomId": self.RTC_ROOM_ID,
            "TaskId": self.RTC_TASK_ID,
        }

    def voice_chat_start_body(self) -> dict:
        if not self.SERVER_URL:
            raise ValueError("请在 .env 配置 SERVER_URL（ngrok 公网地址）")

        return {
            "AppId": self.RTC_APP_ID,
            "RoomId": self.RTC_ROOM_ID,
            "TaskId": self.RTC_TASK_ID,
            "AgentConfig": {
                "TargetUserId": [self.RTC_USER_ID],
                "WelcomeMessage": self.WELCOME_MESSAGE,
                "UserId": self.RTC_BOT_USER_ID,
                "EnableConversationStateCallback": True,
            },
            "Config": {
                "ASRConfig": {
                    "Provider": "volcano",
                    "ProviderParams": {
                        "Mode": "smallmodel",
                        "AppId": self.SPEECH_APP_ID,
                        "Cluster": self.SPEECH_ASR_CLUSTER,
                    },
                },
                "TTSConfig": {
                    "Provider": "volcano",
                    "ProviderParams": {
                        "app": {
                            "appid": self.SPEECH_APP_ID,
                            "cluster": self.SPEECH_TTS_CLUSTER,
                        },
                        "audio": {
                            "voice_type": self.TTS_VOICE_TYPE,
                            "speed_ratio": 1,
                            "pitch_ratio": 1,
                            "volume_ratio": 1,
                        },
                    },
                },
                "LLMConfig": {
                    "Mode": "CustomLLM",
                    "Url": f"{self.SERVER_URL}/api/chat_callback",
                    "Method": "POST",
                    "ApiType": "https" if self.SERVER_URL.startswith("https") else "http",
                },
                "SubtitleConfig": {
                    "DisableRTSSubtitle": False,
                    "SubtitleMode": 0,
                },
                "InterruptMode": 0,
            },
        }

    def validate_required(self) -> list[str]:
        required = [
            "VOLC_ACCESS_KEY",
            "VOLC_SECRET_KEY",
            "ARK_ENDPOINT_ID",
            "ARK_API_KEY",
            "RTC_APP_ID",
            "RTC_ROOM_ID",
            "RTC_USER_ID",
            "RTC_TASK_ID",
            "RTC_BOT_USER_ID",
            "SPEECH_APP_ID",
            "SPEECH_ASR_CLUSTER",
            "SPEECH_TTS_CLUSTER",
            "TTS_VOICE_TYPE",
            "SCENE_ID",
            "SCENE_NAME",
            "SCENE_ICON",
            "WELCOME_MESSAGE",
            "SERVER_URL",
        ]
        missing = [k for k in required if not _env(k)]
        if not self.RTC_TOKEN and not self.RTC_APP_SECRET:
            missing.append("RTC_TOKEN（或 RTC_APP_SECRET）")
        if not _ENV_FILE.is_file():
            missing.append(f".env 文件不存在: {_ENV_FILE}")
        return missing


settings = Config()
