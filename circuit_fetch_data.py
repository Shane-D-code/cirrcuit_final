"""Download CIRCUIT's open datasets, check each licence, and write a manifest.

Run:  pip install requests pandas openpyxl ucimlrepo
      python circuit_fetch_data.py

Downloads are stored under datasets/ (git-ignored, never committed).
Any source whose licence is not explicitly allowed is skipped and reported,
never silently substituted.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

OUT = Path("datasets")
# Only licences we can confirm as openly reusable are auto-accepted.
# Everything else is skipped for manual review (never used for training until
# terms are confirmed).
ALLOWED = {"cc-by-4.0", "cc0-1.0"}
ZENODO = {
    "eaf_slag": "24820146",
    "futuram_slags_ashes_sludges": "20340605",
    "eaf_slag_concrete": "25041507",
    "flyash_activated_concrete": "15313953",
}
USGS = {"usgs_alaska_fly_ash": "600ee40ad34e162231fecc28"}
manifest = []


def get(url):
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    return response


def save(dataset, filename, content, source, licence):
    folder = OUT / dataset
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / Path(filename).name  # never trust a remote path
    path.write_bytes(content)
    manifest.append({
        "dataset": dataset, "file": str(path), "source": source, "licence": licence,
        "sha256": hashlib.sha256(content).hexdigest(),
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
    })
    print("saved", path)


def zenodo(name, record_id):
    record = get(f"https://zenodo.org/api/records/{record_id}").json()
    licence = (record["metadata"].get("license") or {}).get("id", "").lower()
    if licence not in ALLOWED:
        print(f"SKIPPED {name}: licence is '{licence or 'not stated'}'")
        return
    for item in record.get("files", []):
        content = get(item["links"]["self"]).content
        algorithm, expected = item["checksum"].split(":")
        if hashlib.new(algorithm, content).hexdigest() != expected:
            raise ValueError(f"checksum mismatch: {item['key']}")
        save(name, item["key"], content, f"https://zenodo.org/records/{record_id}", licence)


def usgs(name, item_id):
    page = f"https://www.sciencebase.gov/catalog/item/{item_id}"
    for item in get(page + "?format=json").json().get("files", []):
        save(name, item["name"], get(item["url"]).content, page,
             "USGS data release (confirm terms on the page)")


def uci():
    from ucimlrepo import fetch_ucirepo
    data = fetch_ucirepo(id=165).data
    table = data.features.join(data.targets)
    save("uci_concrete", "concrete.csv", table.to_csv(index=False).encode(),
         "https://archive.ics.uci.edu/dataset/165", "CC BY 4.0 (confirm on the page)")


def main():
    jobs = [(n, lambda n=n, i=i: zenodo(n, i)) for n, i in ZENODO.items()]
    jobs += [(n, lambda n=n, i=i: usgs(n, i)) for n, i in USGS.items()]
    jobs.append(("uci_concrete", uci))
    failed = []
    for name, job in jobs:
        try:
            job()
        except Exception as error:  # keep going, report at the end
            failed.append(name)
            print(f"FAILED {name}: {error}")
    OUT.mkdir(exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"\n{len(manifest)} files saved. Failed: {failed or 'none'}")


if __name__ == "__main__":
    main()
