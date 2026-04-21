from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ENV: str = "dev"
    DEBUG: bool = True
    APP_NAME: str = "orange-red-bot"
    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    PUBLIC_BASE_URL: str = "http://127.0.0.1:8000"

    DATABASE_URL: str = "mysql+aiomysql://root:root@localhost:3306/orange_red_bot"
    REDIS_URL: str = "redis://localhost:6379/0"

    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    WX_APPID: str = ""
    WX_APP_SECRET: str = ""

    # Kimi AI 配置
    KIMI_API_KEY: str = ""
    KIMI_API_BASE: str = "https://api.moonshot.cn/v1"
    KIMI_MODEL: str = "moonshot-v1-8k"
    KIMI_MAX_TOKENS: int = 2000
    KIMI_TEMPERATURE: float = 0.7

    # AI 文档配置
    DOCS_DIR: str = "docs/knowledge_base"
    AI_CONVERSATION_HISTORY_LIMIT: int = 5  # 保留最近 5 轮对话
    AI_CONVERSATION_TTL: int = 3600  # Redis 会话过期时间（秒）

    NLS_ACCESS_KEY_ID: str = ""
    NLS_ACCESS_KEY_SECRET: str = ""
    NLS_APP_KEY: str = ""
    NLS_URL: str = "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"
    NLS_REGION_ID: str = "cn-shanghai"
    NLS_META_DOMAIN: str = "nls-meta.cn-shanghai.aliyuncs.com"
    NLS_AUDIO_FORMAT: str = "pcm"
    NLS_SAMPLE_RATE: int = 16000
    NLS_ENABLE_INTERMEDIATE_RESULT: bool = True
    NLS_ENABLE_PUNCTUATION_PREDICTION: bool = True
    NLS_ENABLE_INVERSE_TEXT_NORMALIZATION: bool = True

    # 阿里云 OSS 配置
    OSS_ACCESS_KEY_ID: str = ""
    OSS_ACCESS_KEY_SECRET: str = ""
    OSS_ENDPOINT: str = ""  # 例如：oss-cn-hangzhou.aliyuncs.com
    OSS_BUCKET_NAME: str = ""
    OSS_URL_EXPIRE_SECONDS: int = 3600  # 签名 URL 过期时间（秒）

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
