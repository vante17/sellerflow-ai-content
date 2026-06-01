from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from dotenv import load_dotenv

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

load_dotenv()

from app.pipeline import ShortsPipeline


def read_urls(path: str) -> list[str]:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"URL file not found: {file_path}")
    return [line.strip() for line in file_path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AliExpress Auto Shorts Creator")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--urls", help="Path to a text file containing AliExpress product URLs or IDs")
    group.add_argument("--product-id", help="Single AliExpress product ID or product URL")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pipeline = ShortsPipeline()
    inputs = read_urls(args.urls) if args.urls else [args.product_id]

    results = []
    for value in inputs:
        try:
            result = pipeline.run_for_value(value)
            results.append(result.model_dump(mode="json"))
        except Exception as exc:
            results.append({"input": value, "success": False, "error": str(exc)})

    ok = all(item.get("success") for item in results)
    print(json.dumps({"success": ok, "results": results}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
