import os
import hashlib
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .utils import safe_move, progress_bar


@dataclass
class DedupeStats:
    groups: int = 0
    moved: int = 0
    deleted: int = 0
    bytes_affected: int = 0
    errors: int = 0
    actions: List[str] = None

    def __post_init__(self):
        if self.actions is None:
            self.actions = []


def sha256_file(fp: str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(fp, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def pick_keeper(files: List[str], strategy: str) -> str:
    if strategy == "oldest":
        return min(files, key=lambda p: os.path.getmtime(p))
    if strategy == "largest":
        return max(files, key=lambda p: os.path.getsize(p))
    if strategy == "first_seen":
        return sorted(files)[0]
    # newest default
    return max(files, key=lambda p: os.path.getmtime(p))


def dedupe_files(
    root: str,
    files: List[str],
    duplicates_dir: str,
    action: str,
    keep_strategy: str,
    dry_run: bool,
) -> DedupeStats:
    """
    Dedupe ONLY files. Keep one per group, move/delete the rest.
    Uses optimization: group by size first, hash only same-size candidates.
    """
    st = DedupeStats()
    # group by size
    by_size: Dict[int, List[str]] = {}
    for fp in files:
        try:
            by_size.setdefault(os.path.getsize(fp), []).append(fp)
        except Exception:
            continue

    size_groups = [g for g in by_size.values() if len(g) >= 2]
    total_candidates = sum(len(g) for g in size_groups)

    hashed = 0
    by_hash: Dict[str, List[str]] = {}

    for g in size_groups:
        for fp in g:
            try:
                h = sha256_file(fp)
                by_hash.setdefault(h, []).append(fp)
            except Exception as e:
                st.errors += 1
                st.actions.append(f"[ERROR] hash: {fp}: {e}")
            hashed += 1
            progress_bar(hashed, total_candidates, prefix="Dedupe hashing")

    dup_groups = [sorted(g) for g in by_hash.values() if len(g) >= 2]
    st.groups = len(dup_groups)

    # apply actions
    total_to_process = sum(len(g) for g in dup_groups)
    done = 0

    dup_dir_path = os.path.join(root, duplicates_dir)

    for group in dup_groups:
        try:
            keeper = None if keep_strategy == "all" else pick_keeper(group, keep_strategy)

            for fp in group:
                # если keeper задан — пропускаем его, иначе переносим/удаляем ВСЕ
                if keeper is not None and fp == keeper:
                    continue

                size = os.path.getsize(fp)

                if action == "delete":
                    if dry_run:
                        st.actions.append(f"[DRY-RUN] DELETE {fp}")
                    else:
                        os.remove(fp)
                    st.deleted += 1
                    st.bytes_affected += size
                else:
                    if dry_run:
                        st.actions.append(f"[DRY-RUN] MOVE {fp} -> {dup_dir_path}/")
                    else:
                        safe_move(fp, dup_dir_path)
                    st.moved += 1
                    st.bytes_affected += size

                done += 1
                progress_bar(done, max(total_to_process, 1), prefix="Moving duplicates")
        except Exception as e:
            st.errors += 1
            st.actions.append(f"[ERROR] apply group: {group}: {e}")

    return st
