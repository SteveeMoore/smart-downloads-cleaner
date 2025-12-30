import os
from dataclasses import dataclass
from typing import List, Tuple

from .utils import expand_path


@dataclass
class ScanResult:
    root: str
    files: List[str]          # only files in root (unless recursive=True)
    top_level_dirs: List[str] # directories directly under root (units)
    skipped: List[str]        # skipped paths (excluded)

def scan_managed_dirs(root: str, managed_dirs: List[str], exclude_extensions: List[str]) -> List[str]:
    files: List[str] = []
    exclude_ext_lower = {e.lower() for e in exclude_extensions}

    for d in managed_dirs:
        dp = os.path.join(root, d)
        if not os.path.isdir(dp):
            continue
        for name in os.listdir(dp):
            fp = os.path.join(dp, name)
            if not os.path.isfile(fp):
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext in exclude_ext_lower:
                continue
            files.append(fp)

    return files

def scan_downloads(
    path: str,
    recursive: bool,
    exclude_dirs: List[str],
    exclude_extensions: List[str],
) -> ScanResult:
    root = expand_path(path)
    files: List[str] = []
    dirs: List[str] = []
    skipped: List[str] = []

    if not os.path.isdir(root):
        raise ValueError(f"Not a directory: {root}")

    exclude_dirs_lower = {d.lower() for d in exclude_dirs}
    exclude_ext_lower = {e.lower() for e in exclude_extensions}

    # top-level: list entries
    for name in os.listdir(root):
        full = os.path.join(root, name)
        if os.path.isdir(full):
            if name.lower() in exclude_dirs_lower:
                skipped.append(full)
                continue
            dirs.append(full)
        elif os.path.isfile(full):
            ext = os.path.splitext(name)[1].lower()
            if ext in exclude_ext_lower:
                skipped.append(full)
                continue
            files.append(full)

    if not recursive:
        return ScanResult(root=root, files=files, top_level_dirs=dirs, skipped=skipped)

    # recursive mode: includes files in subdirs except excluded dirs
    # BUT: per your rule, default is False. If enabled, user knows what they do.
    for dirpath, dirnames, filenames in os.walk(root):
        # skip excluded dirs
        dirnames[:] = [d for d in dirnames if d.lower() not in exclude_dirs_lower]
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext in exclude_ext_lower:
                skipped.append(fp)
                continue
            # still exclude anything under excluded dirs implicitly by pruned walk
            if os.path.isfile(fp):
                files.append(fp)

    return ScanResult(root=root, files=sorted(set(files)), top_level_dirs=dirs, skipped=skipped)
