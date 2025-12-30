from dataclasses import dataclass, field
from typing import Dict, List, Optional
import yaml

from .utils import expand_path


@dataclass
class OrganizeConfig:
    enabled: bool = True
    rules: Dict[str, List[str]] = field(default_factory=lambda: {
        "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".tiff", ".bmp", ".heic", ".heif"],
        "Docs": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".md", ".csv"],
        "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
        "Installers": [".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm"],
        "Audio": [".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg"],
        "Video": [".mp4", ".mkv", ".mov", ".avi", ".webm"],
        "Code": [".py", ".js", ".ts", ".java", ".go", ".rs", ".json", ".yaml", ".yml", ".toml"],
    })


@dataclass
class ArchiveConfig:
    enabled: bool = True
    older_than_days: int = 30
    archive_dir: str = "Archive"
    layout: str = "YYYY-MM"  # YYYY or YYYY-MM
    include_top_level_dirs: bool = True  # move top-level directories as whole units
    dir_age_strategy: str = "folder_mtime"  # folder_mtime only (safe)


@dataclass
class DedupeConfig:
    enabled: bool = True
    method: str = "sha256"
    action: str = "move"  # move|delete (default move for safety)
    duplicates_dir: str = "Duplicates"
    keep_strategy: str = "all"  # all|newest|oldest|largest|first_seen



@dataclass
class ReportConfig:
    enabled: bool = True
    report_dir: str = "Reports"
    format: str = "md"  # md|json|txt


@dataclass
class ScanConfig:
    recursive: bool = False  # default OFF: do not touch nested dirs
    exclude_dirs: List[str] = field(default_factory=lambda: ["Archive", "Duplicates", "Reports"])
    exclude_extensions: List[str] = field(default_factory=lambda: [".part", ".tmp", ".crdownload", ".download"])


@dataclass
class AppConfig:
    path: str = "~/Downloads"
    dry_run: bool = False
    mode: str = "all"  # organize|archive|dedupe|all
    scan: ScanConfig = field(default_factory=ScanConfig)
    organize: OrganizeConfig = field(default_factory=OrganizeConfig)
    archive: ArchiveConfig = field(default_factory=ArchiveConfig)
    dedupe: DedupeConfig = field(default_factory=DedupeConfig)
    report: ReportConfig = field(default_factory=ReportConfig)


def load_config(yaml_path: Optional[str]) -> AppConfig:
    cfg = AppConfig()
    if not yaml_path:
        cfg.path = expand_path(cfg.path)
        return cfg

    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    # shallow mapping helpers
    cfg.path = expand_path(data.get("path", cfg.path))
    scan = data.get("scan", {}) or {}
    cfg.scan.recursive = bool(scan.get("recursive", cfg.scan.recursive))
    cfg.scan.exclude_dirs = list(scan.get("exclude_dirs", cfg.scan.exclude_dirs))
    cfg.scan.exclude_extensions = list(scan.get("exclude_extensions", cfg.scan.exclude_extensions))

    org = data.get("organize", {}) or {}
    cfg.organize.enabled = bool(org.get("enabled", cfg.organize.enabled))
    cfg.organize.rules = dict(org.get("rules", cfg.organize.rules))

    arc = data.get("archive", {}) or {}
    cfg.archive.enabled = bool(arc.get("enabled", cfg.archive.enabled))
    cfg.archive.older_than_days = int(arc.get("older_than_days", cfg.archive.older_than_days))
    cfg.archive.archive_dir = str(arc.get("archive_dir", cfg.archive.archive_dir))
    cfg.archive.layout = str(arc.get("layout", cfg.archive.layout))
    cfg.archive.include_top_level_dirs = bool(arc.get("include_top_level_dirs", cfg.archive.include_top_level_dirs))
    cfg.archive.dir_age_strategy = str(arc.get("dir_age_strategy", cfg.archive.dir_age_strategy))

    dd = data.get("dedupe", {}) or {}
    cfg.dedupe.enabled = bool(dd.get("enabled", cfg.dedupe.enabled))
    cfg.dedupe.method = str(dd.get("method", cfg.dedupe.method))
    cfg.dedupe.action = str(dd.get("action", cfg.dedupe.action))
    cfg.dedupe.duplicates_dir = str(dd.get("duplicates_dir", cfg.dedupe.duplicates_dir))
    cfg.dedupe.keep_strategy = str(dd.get("keep_strategy", cfg.dedupe.keep_strategy))

    rp = data.get("report", {}) or {}
    cfg.report.enabled = bool(rp.get("enabled", cfg.report.enabled))
    cfg.report.report_dir = str(rp.get("report_dir", cfg.report.report_dir))
    cfg.report.format = str(rp.get("format", cfg.report.format))

    return cfg
