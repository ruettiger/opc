"""全局配置，基于环境变量"""

import os
from pathlib import Path


ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
OPC_MODEL = os.environ.get("OPC_MODEL", "claude-sonnet-4-6")
OPC_WORKSPACE = os.environ.get("OPC_WORKSPACE", str(Path.cwd()))
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
OPC_MEMORY_ENABLED = os.environ.get("OPC_MEMORY_ENABLED", "true").lower() == "true"
OPC_DB_PATH = os.environ.get("OPC_DB_PATH", "")
