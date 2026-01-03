import os
import time
from dataclasses import dataclass
from datetime import datetime
from typing import List

from .utils import safe_move, ensure_dir, progress_bar
from .organizer import categorize

@dataclass
class ArchiveStats:
    moved_files: int = 0
    moved_dirs: int = 0
    moved_bytes: int = 0
    errors: int = 0
    actions: List[str] = None

    def __post_init__(self):
        if self.actions is None:
            self.actions = []

def archive_target_dir(root: str, archive_dir: str, layout: str) -> str:
    base = os.path.join(root, archive_dir)
    now = datetime.now()
    if layout == "YYYY":
        sub = f"{now.year:04d}"
    else:
        sub = f"{now.year:04d}-{now.month:02d}"
    out = os.path.join(base, sub)
    ensure_dir(out)
    return out


def is_older_than(path: str, older_than_days: int) -> bool:
    # Safe & simple: mtime of file/folder itself
    age_seconds = time.time() - os.path.getmtime(path)
    return age_seconds >= older_than_days * 24 * 3600


def archive_files_and_dirs(
    root: str,
    files: List[str],
    top_level_dirs: List[str],
    archive_dir: str,
    layout: str,
    older_than_days: int,
    include_top_level_dirs: bool,
    dry_run: bool,
    rules: dict,
) -> ArchiveStats:
    st = ArchiveStats()
    dst = archive_target_dir(root, archive_dir, layout)

    # files
    total_files = len(files)
    for i, fp in enumerate(files, 1):
        try:
            if is_older_than(fp, older_than_days):
                size = os.path.getsize(fp)
                category = categorize(fp, rules)
                dst_dir = os.path.join(dst, category)

                if dry_run:
                    st.actions.append(f"[DRY-RUN] MOVE {fp} -> {dst_dir}/")
                else:
                    safe_move(fp, dst_dir)

                st.moved_files += 1
                st.moved_bytes += size
        except Exception as e:
            st.errors += 1
            st.actions.append(f"[ERROR] archive file: {fp}: {e}")
        progress_bar(i, total_files, prefix="Archiving files")

    # dirs as units
    if include_top_level_dirs:
        projects_dir = os.path.join(dst, "Folders")
        total_dirs = len(top_level_dirs)
        for i, dp in enumerate(top_level_dirs, 1):
            try:
                if is_older_than(dp, older_than_days):
                    if dry_run:
                        st.actions.append(f"[DRY-RUN] MOVE DIR {dp} -> {projects_dir}/")
                    else:
                        ensure_dir(projects_dir)
                        name = os.path.basename(dp.rstrip(os.sep))
                        target = os.path.join(projects_dir, name)

                        if os.path.exists(target):
                            k = 1
                            while os.path.exists(f"{target}_{k}"):
                                k += 1
                            target = f"{target}_{k}"

                        os.rename(dp, target)

                    st.moved_dirs += 1
            except Exception as e:
                st.errors += 1
                st.actions.append(f"[ERROR] archive dir: {dp}: {e}")
            progress_bar(i, total_dirs, prefix="Archiving dirs")

    return st
