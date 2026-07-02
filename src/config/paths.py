"""Repository and source-root path helpers (src-layout)."""

from __future__ import annotations

from pathlib import Path

# src/config/paths.py → parents[0]=config, [1]=src, [2]=repo root
SRC_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[2]
