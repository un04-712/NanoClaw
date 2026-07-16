from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FeishuConfig:
    app_id: str = ""
    app_secret: str = ""


@dataclass
class QQConfig:
    app_id: str = ""
    app_secret: str = ""


@dataclass
class WebConfig:
    host: str = "0.0.0.0"
    port: int = 8080


@dataclass
class MCPServerConfig:
    command: str = ""
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)


@dataclass
class NanoClawConfig:
    """NanoClaw 运行配置。"""

    api_key: str = ""
    base_url: str = "https://api.siliconflow.cn/v1"
    model: str = "Pro/moonshotai/Kimi-K2.5"
    workspace: str = "."
    max_iterations: int = 32
    identity_file: str = "identity.md"
    feishu: FeishuConfig = field(default_factory=FeishuConfig)
    qq: QQConfig = field(default_factory=QQConfig)
    web: WebConfig = field(default_factory=WebConfig)
    mcp_servers: dict[str, MCPServerConfig] = field(default_factory=dict)


def _is_ascii_text(value: str) -> bool:
    """检查字符串是否只包含 ASCII 字符。"""
    return value.isascii()


def load_config(config_path: str = "config.json") -> NanoClawConfig:
    """读取配置文件并返回 NanoClawConfig。"""
    config_data: dict[str, Any] = {}

    if os.path.isfile(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as file:
                loaded = json.load(file)
                if isinstance(loaded, dict):
                    config_data = loaded
        except (OSError, json.JSONDecodeError):
            config_data = {}

    feishu_raw = config_data.get("feishu", {})
    feishu_data = feishu_raw if isinstance(feishu_raw, dict) else {}

    qq_raw = config_data.get("qq", {})
    qq_data = qq_raw if isinstance(qq_raw, dict) else {}

    web_raw = config_data.get("web", {})
    web_data = web_raw if isinstance(web_raw, dict) else {}

    mcp_raw = config_data.get("mcp_servers", {})
    mcp_data = mcp_raw if isinstance(mcp_raw, dict) else {}
    mcp_servers: dict[str, MCPServerConfig] = {}
    for server_name, server_cfg in mcp_data.items():
        if not isinstance(server_cfg, dict):
            continue
        args_value = server_cfg.get("args", [])
        env_value = server_cfg.get("env", {})
        mcp_servers[server_name] = MCPServerConfig(
            command=str(server_cfg.get("command", "")).strip(),
            args=list(args_value) if isinstance(args_value, list) else [],
            env=dict(env_value) if isinstance(env_value, dict) else {},
        )

    config = NanoClawConfig(
        api_key=str(config_data.get("api_key", NanoClawConfig.api_key)).strip(),
        base_url=str(config_data.get("base_url", NanoClawConfig.base_url)).strip(),
        model=str(config_data.get("model", NanoClawConfig.model)).strip(),
        workspace=str(config_data.get("workspace", NanoClawConfig.workspace)).strip(),
        max_iterations=int(config_data.get("max_iterations", NanoClawConfig.max_iterations)),
        identity_file=str(config_data.get("identity_file", NanoClawConfig.identity_file)).strip(),
        feishu=FeishuConfig(
            app_id=str(feishu_data.get("app_id", "")).strip(),
            app_secret=str(feishu_data.get("app_secret", "")).strip(),
        ),
        qq=QQConfig(
            app_id=str(qq_data.get("app_id", "")).strip(),
            app_secret=str(qq_data.get("app_secret", "")).strip(),
        ),
        web=WebConfig(
            host=str(web_data.get("host", WebConfig.host)).strip() or WebConfig.host,
            port=int(web_data.get("port", WebConfig.port)),
        ),
        mcp_servers=mcp_servers,
    )

    env_api_key = os.getenv("NANOCLAW_API_KEY")
    if env_api_key:
        env_api_key = env_api_key.strip()
        if _is_ascii_text(env_api_key):
            config.api_key = env_api_key
        else:
            print("提示：环境变量 NANOCLAW_API_KEY 包含非 ASCII 字符，已忽略，改用 config.json 中的 api_key。")

    if config.api_key and not _is_ascii_text(config.api_key):
        print("提示：config.json 中的 api_key 包含非 ASCII 字符，已清空。")
        config.api_key = ""

    return config
