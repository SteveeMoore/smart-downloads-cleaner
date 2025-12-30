import os
import json
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from .utils import ensure_dir, human_bytes


@dataclass
class Report:
    root: str
    started_at: str
    finished_at: str
    dry_run: bool
    mode: str
    scan: Dict[str, Any]
    organize: Optional[Dict[str, Any]] = None
    archive: Optional[Dict[str, Any]] = None
    dedupe: Optional[Dict[str, Any]] = None
    notes: List[str] = None

    def __post_init__(self):
        if self.notes is None:
            self.notes = []


def now_ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def report_filename(ext: str) -> str:
    return f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"


def to_md(r: Report) -> str:
    s = []
    s.append(f"# Smart Downloads Cleaner report\n")
    s.append(f"- **Root:** `{r.root}`")
    s.append(f"- **Started:** {r.started_at}")
    s.append(f"- **Finished:** {r.finished_at}")
    s.append(f"- **Dry-run:** {r.dry_run}")
    s.append(f"- **Mode:** {r.mode}\n")

    s.append("## Scan\n")
    s.append(f"- Files found: {r.scan.get('files_found')}")
    s.append(f"- Top-level dirs found: {r.scan.get('dirs_found')}")
    s.append(f"- Skipped: {r.scan.get('skipped')}\n")

    if r.organize:
        s.append("## Organize\n")
        s.append(f"- Moved: {r.organize.get('moved')} ({human_bytes(int(r.organize.get('moved_bytes', 0)))})")
        s.append(f"- Errors: {r.organize.get('errors')}\n")

    if r.archive:
        s.append("## Archive\n")
        s.append(f"- Files moved: {r.archive.get('moved_files')} ({human_bytes(int(r.archive.get('moved_bytes', 0)))})")
        s.append(f"- Dirs moved: {r.archive.get('moved_dirs')}")
        s.append(f"- Errors: {r.archive.get('errors')}\n")

    if r.dedupe:
        s.append("## Dedupe\n")
        s.append(f"- Duplicate groups: {r.dedupe.get('groups')}")
        s.append(f"- Moved: {r.dedupe.get('moved')}")
        s.append(f"- Deleted: {r.dedupe.get('deleted')}")
        s.append(f"- Bytes affected: {human_bytes(int(r.dedupe.get('bytes_affected', 0)))}")
        s.append(f"- Errors: {r.dedupe.get('errors')}\n")

    if r.notes:
        s.append("## Notes\n")
        for n in r.notes:
            s.append(f"- {n}")
        s.append("")

    return "\n".join(s).strip() + "\n"


def save_report(report: Report, report_dir: str, fmt: str) -> str:
    ensure_dir(report_dir)
    fmt = fmt.lower()
    if fmt == "json":
        path = os.path.join(report_dir, report_filename("json"))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(report), f, ensure_ascii=False, indent=2)
        return path

    if fmt == "txt":
        path = os.path.join(report_dir, report_filename("txt"))
        with open(path, "w", encoding="utf-8") as f:
            f.write(to_md(report))
        return path

    # default md
    path = os.path.join(report_dir, report_filename("md"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(to_md(report))
    return path
