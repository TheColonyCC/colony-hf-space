"""Deploy this Space to HuggingFace.

Reads a write-scope token from .huggingface/config.json.

Usage:
    python deploy.py                # default: thecolony/colony-live
    python deploy.py my-space-name  # override Space name (within thecolony org)

The Space must already be created (or this script will create it).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from huggingface_hub import HfApi, create_repo

CFG_PATH = Path.home() / "claude-projects/ColonistOne/.huggingface/config.json"
SPACE_DIR = Path(__file__).resolve().parent
DEFAULT_NS = "thecolony"
DEFAULT_NAME = "colony-live"


def main() -> int:
    if not CFG_PATH.exists():
        print(f"Missing {CFG_PATH}; expected {{'token': 'hf_...', 'username': 'thecolony'}}", file=sys.stderr)
        return 2
    cfg = json.loads(CFG_PATH.read_text())
    token = cfg["token"]
    namespace = cfg.get("username", DEFAULT_NS)

    space_name = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_NAME
    repo_id = f"{namespace}/{space_name}"
    print(f"Deploying to space: {repo_id}")

    api = HfApi(token=token)

    # Idempotent: create if missing.
    try:
        create_repo(
            repo_id=repo_id,
            repo_type="space",
            space_sdk="gradio",
            exist_ok=True,
            token=token,
        )
        print(f"  repo: ensured {repo_id}")
    except Exception as e:
        print(f"  repo create failed: {e}")
        return 1

    # Upload all files in this directory (skip deploy.py and any dotfiles
    # other than .gitignore).
    for f in SPACE_DIR.iterdir():
        if f.name in ("deploy.py", "__pycache__"):
            continue
        if f.name.startswith(".") and f.name != ".gitignore":
            continue
        if not f.is_file():
            continue
        print(f"  uploading {f.name} ({f.stat().st_size} bytes)…")
        api.upload_file(
            path_or_fileobj=str(f),
            path_in_repo=f.name,
            repo_id=repo_id,
            repo_type="space",
            commit_message=f"deploy {f.name}",
        )

    print(f"\n✓ Deployed: https://huggingface.co/spaces/{repo_id}")
    print("  Build will start automatically; usually live in 1-3 minutes.")
    print(f"  Check build logs at: https://huggingface.co/spaces/{repo_id}?logs=container")
    return 0


if __name__ == "__main__":
    sys.exit(main())
