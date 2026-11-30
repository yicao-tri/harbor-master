"""Entry point of the adapter. The flags are the ones Harbor's adapters take, plus --source-dir:
the benchmark as it is at its pinned release, which Harbor-Master fetches and passes in.
Do not change this file.
"""
import argparse
from pathlib import Path

from .adapter import Adapter


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, required=True, help="The benchmark at its pinned release")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory to write generated tasks")
    parser.add_argument("--limit", type=int, default=None, help="Generate only the first N tasks")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing tasks")
    parser.add_argument("--task-ids", nargs="+", default=None, help="Only generate these task IDs")
    args = parser.parse_args()
    Adapter(args.output_dir, source_dir=args.source_dir, limit=args.limit, overwrite=args.overwrite, task_ids=args.task_ids).run()


if __name__ == "__main__":
    main()
