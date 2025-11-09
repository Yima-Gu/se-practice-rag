"""Utility to create a private database and upload the processed security corpus."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Sequence

import time

# Ensure repository root is on PYTHONPATH when script is executed directly
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from attack_defense_bot import api_client # noqa: E402

DEFAULT_CORPUS_PATH = (
    Path(__file__).resolve().parent.parent
    / "processed_corpus"
    / "ready_for_embedding"
    / "corpus_chunks_filtered.jsonl"
)


def chunked(sequence: Iterable[Dict[str, object]], size: int) -> Iterator[List[Dict[str, object]]]:
    """Yield successive batches from an iterable."""
    batch: List[Dict[str, object]] = []
    for item in sequence:
        batch.append(item)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def collect_existing_databases() -> Sequence[str]:
    response = api_client.list_databases()
    databases = response.get("databases", []) if isinstance(response, dict) else []
    names: List[str] = []
    for entry in databases:
        if isinstance(entry, dict) and "database_name" in entry:
            names.append(str(entry["database_name"]))
        elif isinstance(entry, str):
            names.append(entry)
    return names


def _match_existing_name(requested: str, existing: Sequence[str]) -> Optional[str]:
    for name in existing:
        if name == requested:
            return name
        if name.lower().endswith(requested.lower()):
            return name
    return None


def ensure_database(db_name: str, metric_type: str) -> str:
    existing = collect_existing_databases()
    matched = _match_existing_name(db_name, existing)
    if matched:
        print(f"[info] Database '{matched}' already exists; skipping creation.")
        return matched

    print(f"[info] Creating database '{db_name}' (metric={metric_type})...")
    response = api_client.create_database(db_name, metric_type=metric_type)
    if not response:
        print("[error] No response when creating database.")
        sys.exit(1)

    actual_name = db_name
    if isinstance(response, dict):
        status = response.get("status")
        if status not in {None, "success"} and not response.get("database_name"):
            print(f"[error] Failed to create database: {response}")
            sys.exit(1)
        actual_name = response.get("database_name", db_name)
    else:
        print(f"[warn] Unexpected response format while creating database: {response}")

    print(f"[info] Database created successfully as '{actual_name}'.")
    return actual_name


def load_corpus(corpus_path: Path, skip: int = 0) -> Iterator[Dict[str, object]]:
    if not corpus_path.is_file():
        raise FileNotFoundError(f"Corpus file not found: {corpus_path}")

    emitted = 0
    with corpus_path.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number}: {exc}") from exc

            text = record.get("text", "")
            if not isinstance(text, str) or not text.strip():
                # Skip empty entries to avoid uploading blank documents.
                continue

            metadata = record.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}

            upload_payload: Dict[str, object] = {
                "file": text,
                "metadata": {
                    **metadata,
                    "chunk_id": record.get("id"),
                },
            }
            if skip and emitted < skip:
                emitted += 1
                continue
            emitted += 1
            yield upload_payload


def upload_corpus(
    db_name: str,
    corpus_path: Path,
    batch_size: int,
    skip: int,
    max_retries: int,
    retry_wait: float,
) -> None:
    print(f"[info] Preparing uploads from {corpus_path} (skip={skip})")
    uploads = load_corpus(corpus_path, skip=skip)
    total_uploaded = 0
    for batch in chunked(uploads, batch_size):
        attempt = 0
        while True:
            response = api_client.upload_files(batch, db_name=db_name)
            if response and isinstance(response, dict):
                status = response.get("status")
                if status in {None, "success"} or response.get("file_ids"):
                    break
            if response:
                print(f"[warn] Upload batch returned unexpected result: {response}")
            attempt += 1
            if attempt > max_retries:
                print("[error] Upload batch failed after retries; aborting.")
                sys.exit(1)
            print(f"[info] Retrying batch (attempt {attempt}/{max_retries}) after {retry_wait}s...")
            time.sleep(retry_wait)
        total_uploaded += len(batch)
        overall = total_uploaded + skip
        print(f"    Uploaded {len(batch)} chunks (total this run={total_uploaded}, overall={overall})")
    print(f"[info] Upload complete. Total chunks uploaded this run: {total_uploaded}; overall offset={total_uploaded + skip}")


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload the processed security corpus to a private database.")
    parser.add_argument(
        "--db-name",
        default="security_expert_corpus",
        help="Name of the target database to create/use (default: %(default)s)",
    )
    parser.add_argument(
        "--metric-type",
        default="cosine",
        help="Metric type for the database when creating it (default: %(default)s)",
    )
    parser.add_argument(
        "--corpus-path",
        type=Path,
        default=DEFAULT_CORPUS_PATH,
        help="Path to the corpus_chunks_filtered.jsonl file (default: %(default)s)",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=20,
        help="Number of chunks to upload per request (default: %(default)s)",
    )
    parser.add_argument(
        "--skip",
        type=int,
        default=0,
        help="Skip the first N records in the corpus (useful to resume after partial uploads)",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Maximum retry attempts for a failed batch (default: %(default)s)",
    )
    parser.add_argument(
        "--retry-wait",
        type=float,
        default=3.0,
        help="Seconds to wait between retry attempts (default: %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv or sys.argv[1:])
    actual_name = ensure_database(args.db_name, args.metric_type)
    upload_corpus(
        actual_name,
        args.corpus_path,
        args.batch_size,
        skip=args.skip,
        max_retries=args.max_retries,
        retry_wait=args.retry_wait,
    )


if __name__ == "__main__":
    main()
