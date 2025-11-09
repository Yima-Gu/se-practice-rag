"""Export Q&A and write a numbered, newline-separated formatted file.

This script can either read an existing CSV (`question,answer`) or pull
directly from the Hugging Face `Conard/web_security` dataset. It writes a
plain text file where each example is numbered and separated by a blank line:

1. <question>\n<answer>\n\n2. <question>\n<answer>\n
Usage examples:
  # from HF dataset, 500 examples
  python ./scripts/export_and_format.py --from-hf --limit 500 --output data/formatted_web_security.txt

  # from processed CSV
  python ./scripts/export_and_format.py --from-csv data/processed_web_security.csv --output data/formatted_from_csv.txt --limit 200
"""
from __future__ import annotations

import argparse
import csv
import os
import re
from typing import Iterable

try:
    from datasets import load_dataset
except Exception:
    load_dataset = None


def first_sentences(text: str, max_sent: int = 2) -> str:
    if not text:
        return ""
    s = str(text).strip()
    paras = [p.strip() for p in re.split(r"\n\s*\n", s) if p.strip()]
    first = paras[0] if paras else s
    parts = re.split(r'(?<=[。.!?？])\s*', first)
    parts = [p.strip() for p in parts if p.strip()]
    selected = parts[:max_sent]
    return "".join(selected) if selected else first[:500]


def extract_pair_from_example(example: dict) -> tuple[str, str]:
    q = example.get("question") or example.get("query") or example.get("text") or ""
    a = example.get("answer") or example.get("label") or example.get("answers") or ""
    if isinstance(a, dict) and "text" in a:
        a = a.get("text")
    if isinstance(a, list):
        a = a[0] if a else ""
    return q.strip(), first_sentences(a, max_sent=2).strip()


def main(argv: Iterable[str] | None = None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-csv", type=str, default="", help="Path to existing CSV with columns question,answer")
    parser.add_argument("--from-hf", action="store_true", help="Download from Conard/web_security via Hugging Face")
    parser.add_argument("--limit", type=int, default=200, help="Max number of examples to export")
    parser.add_argument("--output", type=str, default="data/formatted_web_security.txt")
    parser.add_argument("--dataset", type=str, default="Conard/web_security")
    parser.add_argument("--split", type=str, default="train")
    args = parser.parse_args(list(argv) if argv is not None else None)

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)

    items = []
    if args.from_csv:
        with open(args.from_csv, encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            for i, row in enumerate(reader):
                if args.limit and i >= args.limit:
                    break
                q = row.get("question") or row.get("q") or ""
                a = row.get("answer") or row.get("gold") or row.get("a") or ""
                items.append((q.strip(), a.strip()))
    elif args.from_hf:
        if load_dataset is None:
            raise RuntimeError("datasets library not available. Install with: pip install datasets")
        ds = load_dataset(args.dataset, split=args.split)
        n = min(len(ds), args.limit) if args.limit and args.limit > 0 else len(ds)
        for i in range(n):
            q, a = extract_pair_from_example(ds[i])
            items.append((q, a))
    else:
        raise RuntimeError("Specify either --from-csv or --from-hf")

    # Write numbered, newline-separated output
    with open(args.output, "w", encoding="utf-8") as fh:
        for idx, (q, a) in enumerate(items, start=1):
            fh.write(f"{idx}. {q}\n")
            fh.write(f"{a}\n\n")

    print(f"Wrote {len(items)} examples to {args.output}")


if __name__ == "__main__":
    main()
