"""سطر الأوامر: عنوان أو أكتر ← حقول، JSON، أو CSV."""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys

from .parser import FIELDS, format_address, parse_address

CSV_FIELDS = list(FIELDS) + ["country_name", "key", "missing", "raw"]


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8-sig") as handle:
        return handle.read()


def _addresses(text: str) -> list:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _print_human(results) -> None:
    for number, result in enumerate(results, start=1):
        print(f"{number}. {format_address(result) or '—'}")
        print(f"   الأصل: {result['raw']}")
        if result["missing"]:
            print(f"   ناقص: {'، '.join(result['missing'])}")
        if result["extra"]:
            print(f"   مش متصنّف: {'، '.join(result['extra'])}")
        print()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="arabic_address_parser",
        description="يحلّل عنوان عربي حر ويطلّع الشارع والمبنى والدور والشقة والحي والمدينة والمحافظة",
    )
    parser.add_argument("path", help="ملف فيه عنوان في كل سطر، أو - للقراءة من stdin")
    parser.add_argument("--json", action="store_true", help="اطبع JSON")
    parser.add_argument("--csv", action="store_true", help="اطبع CSV جاهز لإكسل")
    args = parser.parse_args(argv)

    try:
        text = _read(args.path)
    except OSError as error:
        print(f"مش قادر أقرأ الملف: {error}", file=sys.stderr)
        return 2

    results = [parse_address(line) for line in _addresses(text)]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif args.csv:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for result in results:
            row = dict(result)
            row["missing"] = " ".join(result["missing"])
            writer.writerow(row)
        print(buffer.getvalue().strip())
    else:
        _print_human(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
