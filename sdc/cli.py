import os
import argparse

from .config import load_config, AppConfig
from .scanner import scan_downloads, scan_managed_dirs
from .organizer import organize_files
from .archiver import archive_files_and_dirs
from .dedupe import dedupe_files
from .report import Report, now_ts, save_report
from .utils import expand_path


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="smart-downloads-cleaner",
        description="Clean Downloads: organize by type, archive old items, and dedupe files safely.",
    )
    p.add_argument("--path", default=None, help='Downloads folder path (default: config or "~/Downloads").')
    p.add_argument("--config", default=None, help="Path to YAML config (optional).")
    p.add_argument("--dry-run", action="store_true", help="Do not change anything; only show planned actions.")

    p.add_argument(
        "--mode",
        choices=["organize", "archive", "dedupe", "all"],
        default=None,
        help="What to run (default: config or all).",
    )

    p.add_argument("--recursive", action="store_true", help="Scan recursively (NOT recommended by default).")

    # archive overrides
    p.add_argument("--older-than-days", type=int, default=None, help="Archive items older than N days.")
    p.add_argument("--no-archive-dirs", action="store_true", help="Do not archive top-level directories (projects).")

    # dedupe overrides
    p.add_argument("--duplicates-action", choices=["move", "delete"], default=None, help="Dedupe action.")
    p.add_argument("--keep-strategy", choices=["all", "newest", "oldest", "largest", "first_seen"], default=None)

    return p


def apply_cli_overrides(cfg: AppConfig, args: argparse.Namespace) -> AppConfig:
    if args.path:
        cfg.path = expand_path(args.path)
    cfg.dry_run = bool(args.dry_run) or cfg.dry_run

    if args.mode:
        cfg.mode = args.mode

    # recursive: CLI can enable it
    if args.recursive:
        cfg.scan.recursive = True

    if args.older_than_days is not None:
        cfg.archive.older_than_days = int(args.older_than_days)

    if args.no_archive_dirs:
        cfg.archive.include_top_level_dirs = False

    if args.duplicates_action:
        cfg.dedupe.action = args.duplicates_action

    if args.keep_strategy:
        cfg.dedupe.keep_strategy = args.keep_strategy

    return cfg


def main():
    args = build_parser().parse_args()
    cfg = load_config(args.config)
    cfg = apply_cli_overrides(cfg, args)

    started = now_ts()

    # Scan
    scan_res = scan_downloads(
        path=cfg.path,
        recursive=cfg.scan.recursive,
        exclude_dirs=cfg.scan.exclude_dirs,
        exclude_extensions=cfg.scan.exclude_extensions,
    )

    # Important: even if recursive scanning is enabled, we still never "touch" dirs by dedupe.
    # Also: we never organize inside directories. We only organize files list produced by scanner.
    # (In recursive mode scanner includes nested files; user explicitly requested it.)

    organize_stats = None
    archive_stats = None
    dedupe_stats = None

    if cfg.mode in ("organize", "all") and cfg.organize.enabled:
        organize_stats = organize_files(
            root=scan_res.root,
            files=scan_res.files,
            rules=cfg.organize.rules,
            dry_run=cfg.dry_run,
        )

    # refresh scan lists after organize (files may have moved)
    # For simplicity: rescan top-level only if not recursive; if recursive, keep as-is.
    if cfg.mode in ("archive", "all") and cfg.archive.enabled:
        scan_res = scan_downloads(
            path=cfg.path,
            recursive=False,
            exclude_dirs=cfg.scan.exclude_dirs,
            exclude_extensions=cfg.scan.exclude_extensions,
        )

        managed_dir_names = list(cfg.organize.rules.keys())  # Images, Docs, Archives, ...
        managed_files = scan_managed_dirs(
            root=scan_res.root,
            managed_dirs=managed_dir_names,
            exclude_extensions=cfg.scan.exclude_extensions,
        )

        files_for_archive = sorted(set(scan_res.files + managed_files))

        archive_stats = archive_files_and_dirs(
            root=scan_res.root,
            files=files_for_archive,
            top_level_dirs=scan_res.top_level_dirs,
            archive_dir=cfg.archive.archive_dir,
            layout=cfg.archive.layout,
            older_than_days=cfg.archive.older_than_days,
            include_top_level_dirs=cfg.archive.include_top_level_dirs,
            dry_run=cfg.dry_run,
            rules=cfg.organize.rules,
        )

    if cfg.mode in ("dedupe", "all") and cfg.dedupe.enabled:
        scan_for_dedupe = scan_downloads(
            path=cfg.path,
            recursive=False,  # важно: не включаем рекурсию, чтобы не лезть в проекты
            exclude_dirs=cfg.scan.exclude_dirs,
            exclude_extensions=cfg.scan.exclude_extensions,
        )

        managed_dir_names = list(cfg.organize.rules.keys())  # Images, Docs, Archives, ...
        managed_files = scan_managed_dirs(
            root=scan_for_dedupe.root,
            managed_dirs=managed_dir_names,
            exclude_extensions=cfg.scan.exclude_extensions,
        )

        files_for_dedupe = sorted(set(scan_for_dedupe.files + managed_files))

        dedupe_stats = dedupe_files(
            root=scan_for_dedupe.root,
            files=files_for_dedupe,
            duplicates_dir=cfg.dedupe.duplicates_dir,
            action=cfg.dedupe.action,
            keep_strategy=cfg.dedupe.keep_strategy,
            dry_run=cfg.dry_run,
        )

    finished = now_ts()

    # Build report
    rep = Report(
        root=scan_res.root,
        started_at=started,
        finished_at=finished,
        dry_run=cfg.dry_run,
        mode=cfg.mode,
        scan={
            "files_found": len(scan_res.files),
            "dirs_found": len(scan_res.top_level_dirs),
            "skipped": len(scan_res.skipped),
            "excluded_dirs": cfg.scan.exclude_dirs,
            "excluded_extensions": cfg.scan.exclude_extensions,
            "recursive": cfg.scan.recursive,
        },
        organize=None if not organize_stats else {
            "moved": organize_stats.moved,
            "moved_bytes": organize_stats.moved_bytes,
            "errors": organize_stats.errors,
        },
        archive=None if not archive_stats else {
            "moved_files": archive_stats.moved_files,
            "moved_dirs": archive_stats.moved_dirs,
            "moved_bytes": archive_stats.moved_bytes,
            "errors": archive_stats.errors,
        },
        dedupe=None if not dedupe_stats else {
            "groups": dedupe_stats.groups,
            "moved": dedupe_stats.moved,
            "deleted": dedupe_stats.deleted,
            "bytes_affected": dedupe_stats.bytes_affected,
            "errors": dedupe_stats.errors,
        },
        notes=[
            "Top-level directories are treated as projects: not organized and never deduplicated.",
            "Archives are treated as files; contents are not inspected.",
            "Default dedupe action is MOVE (safe). Use delete only if you know what you are doing.",
        ],
    )

    if cfg.report.enabled:
        report_dir = os.path.join(scan_res.root, cfg.report.report_dir)
        path = save_report(rep, report_dir=report_dir, fmt=cfg.report.format)
        print(f"Report saved: {path}")
    else:
        print("Report disabled.")

    print("Done.")


if __name__ == "__main__":
    main()
