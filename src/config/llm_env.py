"""Zero-dependency loader and validator for LLM API environment configuration.

Designed to run out-of-the-box from a clean repository clone using only the
Python standard library.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Dict

PLACEHOLDER_KEYS = {"", "your_api_key_here", "changeme", "replace_me"}


def parse_env_file(env_path: Path) -> Dict[str, str]:
    parsed: Dict[str, str] = {}
    if not env_path.exists():
        return parsed
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("\"").strip("'")
        if key:
            parsed[key] = value
    return parsed


def load_llm_config(repo_root: Path | None = None) -> Dict[str, str]:
    root = repo_root or Path(__file__).resolve().parents[2]
    config = parse_env_file(root / ".env.example")
    config.update(parse_env_file(root / ".env"))
    for key in list(config.keys()):
        if key in os.environ and os.environ[key] != "":
            config[key] = os.environ[key]
    return config


def mask_secret(secret: str) -> str:
    if not secret or secret in PLACEHOLDER_KEYS:
        return "<unset/placeholder>"
    if len(secret) <= 8:
        return "***"
    return f"{secret[:4]}...{secret[-4:]}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LLM API .env configuration")
    parser.add_argument("--require-live-key", action="store_true")
    args = parser.parse_args()

    cfg = load_llm_config()
    api_key = cfg.get("LLM_API_KEY", "")
    is_live = api_key not in PLACEHOLDER_KEYS

    print(f"LLM_PROVIDER={cfg.get('LLM_PROVIDER', '')}")
    print(f"LLM_MODEL={cfg.get('LLM_MODEL', '')}")
    print(f"LLM_MONTHLY_BUDGET_USD={cfg.get('LLM_MONTHLY_BUDGET_USD', '')}")
    print(f"LLM_API_KEY={mask_secret(api_key)}")
    print(f"MODE={'LIVE_API_CONFIGURED' if is_live else 'TEMPLATE_OR_OFFLINE_SAFE'}")

    if args.require_live_key and not is_live:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
