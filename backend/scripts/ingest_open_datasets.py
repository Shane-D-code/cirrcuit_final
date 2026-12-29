"""Ingest CIRCUIT open datasets into ML reference data (Phase 2).

Run from the repository root::

    backend/.venv/bin/python backend/scripts/ingest_open_datasets.py

Prints columns, units and sample rows for every downloaded file before any
mapping, then registers versions, loads staging, maps to public reference
data, and prints the data quality report. Re-running is idempotent.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
BACKEND = REPO_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import pandas as pd  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.modules.ml_intelligence.services.open_dataset_ingestion import (
    OpenDatasetIngestionService,  # noqa: E402
)


def _read_file(source_file: str) -> pd.DataFrame:
    path = Path(source_file)
    if not path.exists():
        path = REPO_ROOT / "datasets" / source_file
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, sep=None, engine="python")
        except Exception as exc:  # pragma: no cover - try next combo
            last_error = exc
    raise RuntimeError(f"Could not read {path}: {last_error}")


def print_inspection_report(manifest_path: Path) -> None:
    """Print columns, units and sample rows before mapping anything."""
    manifest = json.loads(manifest_path.read_text())
    print("=" * 100)
    print("PHASE 2 PRE-MAPPING INSPECTION REPORT")
    print(f"Generated: {datetime.now(UTC).isoformat()}")
    print("=" * 100)
    for entry in manifest:
        dataset = entry["dataset"]
        source_file = entry["file"]
        print("\n" + "=" * 100)
        print(f"DATASET: {dataset}")
        print(f"FILE: {source_file}")
        print(f"SOURCE: {entry['source']}")
        print(f"LICENCE: {entry['licence']}")
        print(f"SHA-256: {entry['sha256']}")
        print(f"DOWNLOADED: {entry['downloaded_at']}")
        try:
            df = _read_file(source_file)
            print(f"SHAPE: rows={len(df)} columns={len(df.columns)}")
            print("COLUMNS:", list(df.columns))
            # Unit hints: columns ending in _pct are percent; _kgm3 are kg/m3.
            unit_hints = {
                c: ("%" if c.endswith("_pct") else "kg/m3" if c.endswith("_kgm3") else "")
                for c in df.columns
            }
            print("UNIT HINTS:", unit_hints)
            print("SAMPLE ROWS (first 3):")
            print(df.head(3).to_string(max_cols=30))
        except Exception as exc:
            print(f"READ ERROR: {exc}")


def main() -> int:
    manifest_path = REPO_ROOT / "datasets" / "manifest.json"
    if not manifest_path.exists():
        print(f"Manifest not found: {manifest_path}. Run circuit_fetch_data.py first.")
        return 1

    print_inspection_report(manifest_path)

    session = SessionLocal()
    try:
        service = OpenDatasetIngestionService(session)

        print("\n" + "=" * 100)
        print("PHASE 2 STEP 1: REGISTER DATASET VERSIONS")
        print("=" * 100)
        registered = service.register_dataset_versions(manifest_path)
        for row in registered:
            print(
                f"registered {row.dataset_name} v={row.version} rows={row.row_count} "
                f"licence={row.licence} sha256={row.sha256[:12]}..."
            )

        print("\n" + "=" * 100)
        print("PHASE 2 STEP 2: LOAD STAGING (raw rows unchanged)")
        print("=" * 100)
        counts = service.load_staging(manifest_path)
        for dataset, n in counts.items():
            print(f"staged {dataset}: {n} raw rows")

        print("\n" + "=" * 100)
        print("PHASE 2 STEP 3: MAP TO PUBLIC REFERENCE DATA")
        print("=" * 100)
        mapping = service.map_to_reference()
        print(json.dumps(mapping, indent=2, default=str))

        print("\n" + "=" * 100)
        print("PHASE 2 STEP 4: DATA QUALITY REPORT")
        print("=" * 100)
        quality = service.data_quality_report()
        print(json.dumps(quality, indent=2, default=str))

        print("\nPhase 2 ingestion complete.")
        return 0
    finally:
        session.close()


if __name__ == "__main__":
    raise SystemExit(main())
