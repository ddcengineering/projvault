import argparse
import asyncio
import logging
import sys

from projvault.config import settings

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("projvault.worker")


def cmd_watch():
    """Start file watcher + scheduler."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    from projvault.worker.watcher import start_watcher
    from projvault.worker.scheduler import run_scheduler
    from projvault.worker.indexer import full_scan

    logger.info("Starting ProjVault worker (watching %s)", settings.project_dir)

    # Initial scan
    loop.run_until_complete(full_scan())

    # Start watcher
    observer = start_watcher(loop)

    # Run scheduler
    try:
        loop.run_until_complete(run_scheduler())
    except KeyboardInterrupt:
        logger.info("Shutting down worker")
        observer.stop()
        observer.join()


def cmd_scan():
    """Run one-time full directory scan."""
    from projvault.worker.indexer import full_scan
    stats = asyncio.run(full_scan())
    print(f"Scan complete: {stats}")


def cmd_reindex():
    """Drop and rebuild all file/drawing records."""
    from projvault.worker.indexer import reindex
    stats = asyncio.run(reindex())
    print(f"Reindex complete: {stats}")


def main():
    parser = argparse.ArgumentParser(prog="projvault-worker", description="ProjVault Worker")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("watch", help="Start file watcher + scheduler")
    sub.add_parser("scan", help="Run one-time full directory scan")
    sub.add_parser("reindex", help="Drop and rebuild all file/drawing records")

    args = parser.parse_args()
    if args.command == "watch":
        cmd_watch()
    elif args.command == "scan":
        cmd_scan()
    elif args.command == "reindex":
        cmd_reindex()
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
