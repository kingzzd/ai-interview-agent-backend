from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


class ConfigError(Exception):
    """配置读取失败时抛出的异常。"""

    def __init__(self, message: str) -> None:
        super().__init__(f"配置错误：{message}")


@dataclass(frozen=True)
class Settings:
    """后端服务配置。"""

    app_name: str
    app_version: str


def load_settings() -> Settings:
    """从当前工作目录的 .env 文件读取后端服务配置。"""
    env_path = Path(".env")

    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)

    app_name = os.getenv("APP_NAME", "").strip()
    app_version = os.getenv("APP_VERSION", "").strip()

    if not app_name:
        raise ConfigError("缺少 APP_NAME，请检查 .env 文件")
    if not app_version:
        raise ConfigError("缺少 APP_VERSION，请检查 .env 文件")

    return Settings(
        app_name=app_name,
        app_version=app_version,
    )


settings = load_settings()