import os
import sys
import shutil
from dataclasses import dataclass
from typing import Optional


@dataclass
class MoveResult:
    src: str
    dst: str
    size_bytes: int


def human_bytes(n: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    x = float(n)
    for u in units:
        if x < 1024.0:
            return f"{x:.2f} {u}"
        x /= 1024.0
    return f"{x:.2f} PB"


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def safe_move(src: str, dst_dir: str) -> str:
    """
    Move src into dst_dir. If name exists, append _1, _2, ...
    Returns final destination path.
    """
    ensure_dir(dst_dir)
    base = os.path.basename(src)
    name, ext = os.path.splitext(base)
    dst = os.path.join(dst_dir, base)

    i = 1
    while os.path.exists(dst):
        dst = os.path.join(dst_dir, f"{name}_{i}{ext}")
        i += 1

    shutil.move(src, dst)
    return dst


def progress_bar(current: int, total: int, prefix: str = "", width: int = 28) -> None:
    if total <= 0:
        return
    current = min(max(current, 0), total)
    pct = (current / total) * 100.0
    filled = int(width * current / total)
    bar = "#" * filled + "-" * (width - filled)
    msg = f"\r{prefix} [{bar}] {pct:6.2f}% ({current}/{total})"
    sys.stdout.write(msg)
    sys.stdout.flush()
    if current == total:
        sys.stdout.write("\n")
        sys.stdout.flush()


def expand_path(p: str) -> str:
    return os.path.abspath(os.path.expanduser(p))
