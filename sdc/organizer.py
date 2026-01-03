import os
from dataclasses import dataclass
from typing import Dict, List, Optional

from .utils import safe_move, progress_bar


@dataclass
class OrganizeStats:
    moved: int = 0
    moved_bytes: int = 0
    errors: int = 0
    actions: List[str] = None

    def __post_init__(self):
        if self.actions is None:
            self.actions = []


def categorize(path: str, rules: Dict[str, List[str]]) -> Optional[str]:
    ext = os.path.splitext(path)[1].lower()
    for category, exts in rules.items():
        if ext in {e.lower() for e in exts}:
            return category
    return "Other"


def organize_files(
    root: str,
    files: List[str],
    rules: Dict[str, List[str]],
    dry_run: bool,
) -> OrganizeStats:
    st = OrganizeStats()
    total = len(files)

    for i, fp in enumerate(files, 1):
        cat = categorize(fp, rules)
        if not cat:
            progress_bar(i, total, prefix="Organizing")
            continue

        dst_dir = os.path.join(root, cat)
        try:
            size = os.path.getsize(fp)
            if dry_run:
                st.actions.append(f"[DRY-RUN] MOVE {fp} -> {dst_dir}/")
            else:
                safe_move(fp, dst_dir)
            st.moved += 1
            st.moved_bytes += size
        except Exception as e:
            st.errors += 1
            st.actions.append(f"[ERROR] organize: {fp}: {e}")

        progress_bar(i, total, prefix="Organizing")

    return st
