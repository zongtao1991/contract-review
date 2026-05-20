"""配置管理模块

使用环境变量管理所有配置，提高安全性和可维护性
"""

import os
import re
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, field


BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"
TEMPLATES_DIR = BASE_DIR / "templates"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)


def get_bool_env(name: str, default: bool = False) -> bool:
    """获取布尔类型环境变量"""
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in ('1', 'true', 'yes', 'on')


def get_int_env(name: str, default: int) -> int:
    """获取整数类型环境变量"""
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def get_list_env(name: str, default: List[str] = None, separator: str = ',') -> List[str]:
    """获取列表类型环境变量"""
    value = os.getenv(name)
    if value is None:
        return default or []
    return [item.strip() for item in value.split(separator) if item.strip()]


@dataclass
class AppConfig:
    """应用主配置"""
    
    host: str = os.getenv("APP_HOST", "0.0.0.0")
    port: int = get_int_env("APP_PORT", 8080)
    debug: bool = get_bool_env("APP_DEBUG", False)
    version: str = "2.2"
    title: str = "合同审查平台"
    description: str = "AI + 规则混合驱动的合同审查平台"
    
    max_file_size: int = get_int_env("MAX_FILE_SIZE", 100 * 1024 * 1024)
    slice_threshold: int = get_int_env("SLICE_THRESHOLD", 10 * 1024 * 1024)
    allowed_extensions: set = field(
        default_factory=lambda: set(get_list_env(
            "ALLOWED_EXTENSIONS",
            default=[".docx", ".pdf"]
        ))
    )


@dataclass
class AdminConfig:
    """管理员配置"""
    
    username: str = os.getenv("ADMIN_USERNAME", "admin")
    password: str = os.getenv("ADMIN_PASSWORD", "admin123")
    session_expire_hours: int = get_int_env("SESSION_EXPIRE_HOURS", 24)
    
    require_secure_password: bool = get_bool_env("REQUIRE_SECURE_PASSWORD", False)
    
    def is_password_secure(self) -> bool:
        """检查密码是否符合安全要求"""
        if not self.require_secure_password:
            return True
        
        password = self.password
        if len(password) < 8:
            return False
        if not re.search(r'[A-Z]', password):
            return False
        if not re.search(r'[a-z]', password):
            return False
        if not re.search(r'[0-9]', password):
            return False
        return True


@dataclass
class CORSConfig:
    """CORS 配置"""
    
    enabled: bool = get_bool_env("CORS_ENABLED", True)
    allow_origins: List[str] = field(
        default_factory=lambda: get_list_env(
            "ALLOW_ORIGINS",
            default=["*"]
        )
    )
    allow_credentials: bool = get_bool_env("ALLOW_CREDENTIALS", True)
    allow_methods: List[str] = field(
        default_factory=lambda: get_list_env(
            "ALLOW_METHODS",
            default=["*"]
        )
    )
    allow_headers: List[str] = field(
        default_factory=lambda: get_list_env(
            "ALLOW_HEADERS",
            default=["*"]
        )
    )
    
    def get_fastapi_config(self) -> dict:
        """获取 FastAPI CORS 中间件配置"""
        return {
            "allow_origins": self.allow_origins,
            "allow_credentials": self.allow_credentials,
            "allow_methods": self.allow_methods,
            "allow_headers": self.allow_headers,
        }


@dataclass
class RateLimitConfig:
    """速率限制配置"""
    
    enabled: bool = get_bool_env("RATE_LIMIT_ENABLED", False)
    login_attempts: int = get_int_env("LOGIN_RATE_LIMIT", 5)
    login_window_seconds: int = get_int_env("LOGIN_WINDOW_SECONDS", 300)
    upload_limit: int = get_int_env("UPLOAD_RATE_LIMIT", 10)
    upload_window_seconds: int = get_int_env("UPLOAD_WINDOW_SECONDS", 60)


@dataclass
class LogConfig:
    """日志配置"""
    
    app_log_file: Path = LOGS_DIR / "app.log"
    ai_log_file: Path = LOGS_DIR / "ai_calls.log"
    rotation: str = os.getenv("LOG_ROTATION", "10 MB")
    retention: str = os.getenv("LOG_RETENTION", "30 days")
    level: str = os.getenv("LOG_LEVEL", "INFO")
    format: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"


@dataclass
class AIConfig:
    """AI 服务配置"""
    
    provider: str = os.getenv("AI_PROVIDER", "mock").lower()
    request_timeout: int = get_int_env("AI_REQUEST_TIMEOUT", 60)
    max_retries: int = get_int_env("AI_MAX_RETRIES", 3)
    retry_delay: int = get_int_env("AI_RETRY_DELAY", 2)
    
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "")
    
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    google_model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    
    def has_any_provider(self) -> bool:
        """检查是否有可用的真实 AI 提供者"""
        return bool(self.openai_api_key or self.anthropic_api_key or self.google_api_key)


@dataclass
class ReviewConfig:
    """审查配置"""
    
    enable_text_error_check: bool = get_bool_env("ENABLE_TEXT_ERROR_CHECK", True)
    enable_ambiguity_check: bool = get_bool_env("ENABLE_AMBIGUITY_CHECK", True)
    enable_legal_check: bool = get_bool_env("ENABLE_LEGAL_CHECK", True)
    enable_ai_check: bool = get_bool_env("ENABLE_AI_CHECK", True)
    
    max_typos_for_high_risk: int = get_int_env("MAX_TYPOS_FOR_HIGH_RISK", 10)
    max_ambiguities_for_high_risk: int = get_int_env("MAX_AMBIGUITIES_FOR_HIGH_RISK", 5)
    max_legal_issues_for_high_risk: int = get_int_env("MAX_LEGAL_ISSUES_FOR_HIGH_RISK", 3)
    
    confidence_threshold_low: float = float(os.getenv("CONFIDENCE_THRESHOLD_LOW", "0.6"))
    confidence_threshold_medium: float = float(os.getenv("CONFIDENCE_THRESHOLD_MEDIUM", "0.8"))
    confidence_threshold_high: float = float(os.getenv("CONFIDENCE_THRESHOLD_HIGH", "0.95"))


@dataclass
class StorageConfig:
    """存储配置"""
    
    persist_tasks: bool = get_bool_env("PERSIST_TASKS", True)
    max_history_records: int = get_int_env("MAX_HISTORY_RECORDS", 1000)
    task_storage_file: Path = BASE_DIR / "task_storage.json"
    templates_file: Path = BASE_DIR / "templates.json"
    laws_file: Path = BASE_DIR / "laws.json"
    
    cleanup_interval_hours: int = get_int_env("CLEANUP_INTERVAL_HOURS", 24)
    auto_cleanup_old_files: bool = get_bool_env("AUTO_CLEANUP_OLD_FILES", False)
    file_retention_days: int = get_int_env("FILE_RETENTION_DAYS", 30)


class Config:
    """统一配置入口"""
    
    _instance: Optional['Config'] = None
    
    def __init__(self):
        self.app = AppConfig()
        self.admin = AdminConfig()
        self.cors = CORSConfig()
        self.rate_limit = RateLimitConfig()
        self.log = LogConfig()
        self.ai = AIConfig()
        self.review = ReviewConfig()
        self.storage = StorageConfig()
        
        self.UPLOAD_DIR = UPLOAD_DIR
        self.OUTPUT_DIR = OUTPUT_DIR
        self.REPORTS_DIR = REPORTS_DIR
        self.LOGS_DIR = LOGS_DIR
        self.TEMPLATES_DIR = TEMPLATES_DIR
    
    @classmethod
    def get_instance(cls) -> 'Config':
        """获取配置单例"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def to_dict(self) -> dict:
        """转换为字典（用于调试，不包含敏感信息）"""
        return {
            "app": {
                "host": self.app.host,
                "port": self.app.port,
                "debug": self.app.debug,
                "version": self.app.version,
                "max_file_size_mb": self.app.max_file_size // (1024 * 1024),
                "slice_threshold_mb": self.app.slice_threshold // (1024 * 1024),
                "allowed_extensions": list(self.app.allowed_extensions),
            },
            "admin": {
                "username": self.admin.username,
                "session_expire_hours": self.admin.session_expire_hours,
                "require_secure_password": self.admin.require_secure_password,
            },
            "cors": {
                "enabled": self.cors.enabled,
                "allow_origins": self.cors.allow_origins,
            },
            "rate_limit": {
                "enabled": self.rate_limit.enabled,
            },
            "ai": {
                "provider": self.ai.provider,
                "has_any_provider": self.ai.has_any_provider(),
                "openai_model": self.ai.openai_model if self.ai.openai_api_key else "not configured",
                "anthropic_model": self.ai.anthropic_model if self.ai.anthropic_api_key else "not configured",
                "google_model": self.ai.google_model if self.ai.google_api_key else "not configured",
            },
            "review": {
                "enable_text_error_check": self.review.enable_text_error_check,
                "enable_ambiguity_check": self.review.enable_ambiguity_check,
                "enable_legal_check": self.review.enable_legal_check,
                "enable_ai_check": self.review.enable_ai_check,
            },
            "storage": {
                "persist_tasks": self.storage.persist_tasks,
                "max_history_records": self.storage.max_history_records,
            }
        }


def get_config() -> Config:
    """获取配置实例"""
    return Config.get_instance()
