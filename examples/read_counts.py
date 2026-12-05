"""Read invented count and estimate tables through the Naampata API."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow as pa
import pyarrow.parquet as pq

from naampata import Population


def example(directory: Path) -> None:
    """Create and query a miniature pack in a fresh directory.

    Args:
        directory: Empty temporary directory for the example tables.
    """
    manifest = {
        "schema_version": 1,
        "adult_jati": {"assumed_adult_share": 0.544},
        "coverage": {source: [{"level": "state"}] for source in ("roll", "mahadalit")},
        "jati_labels": {"demo-a": "Example A", "demo-b": "Example B"},
    }
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    roll = directory / "roll/indexed/exact"
    roll.mkdir(parents=True)
    pq.write_table(
        pa.table({"surname": ["demo"], "records": [600], "area_total": [2000]}),
        roll / "state.parquet",
    )
    households = directory / "mahadalit/jati"
    households.mkdir(parents=True)
    pq.write_table(
        pa.table(
            {
                "surname": ["demo", "demo"],
                "jati_code": ["demo-a", "demo-b"],
                "records": [60, 40],
                "surname_records": [100, 100],
                "pct_of_surname": [60.0, 40.0],
            }
        ),
        households / "state.parquet",
    )
    estimates = directory / "adult_jati"
    estimates.mkdir()
    members = [250, 150]
    adults = [n * 68 / 125 for n in members]
    pq.write_table(
        pa.table(
            {
                "surname": ["demo", "demo"],
                "jati_code": ["demo-a", "demo-b"],
                "jati_households": [60, 40],
                "jati_members": members,
                "estimated_adults": adults,
                "matched_electors": [600, 600],
                "estimated_share": [n / 600 for n in adults],
                "status": ["estimated", "estimated"],
            }
        ),
        estimates / "state.parquet",
    )
    counts = Population(directory)
    for row in counts.surnames("roll", surname="demo").to_pylist():
        print(f"{row['records']} of {row['area_total']} elector records")  # noqa: T201
    for row in counts.jatis("demo").to_pylist():
        print(f"{row['jati_label']}: {row['jati_households']} households")  # noqa: T201
    for row in counts.estimate_jatis("demo").to_pylist():
        share = row["estimated_share"]
        print(f"{row['jati_label']}: {share:.1%} of demo electors")  # noqa: T201


if __name__ == "__main__":
    with TemporaryDirectory() as temporary:
        example(Path(temporary))
