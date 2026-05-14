from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"

with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
    CONFIG = json.load(config_file)

WORKSPACE_ROOT = (PROJECT_ROOT / CONFIG["workspace_root"]).resolve()
USERS_DB = (PROJECT_ROOT / CONFIG["users_db"]).resolve()
DEFAULT_QUOTA_BYTES = int(CONFIG["default_quota_bytes"])

WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)
if not USERS_DB.exists():
    USERS_DB.write_text("{}\n", encoding="utf-8")
