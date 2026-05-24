"""Idempotent BigQuery seed.

Creates the dataset `medsupply_ops_dev` in `us-central1` and loads the three
provided CSVs into typed tables matching the documented schema for the
orders / suppliers / inventory_snapshots tables:

    - orders               (500 rows)
    - suppliers            (20 rows)
    - inventory_snapshots  (1200 rows)

Auth uses Application Default Credentials. Run via:

    uv run python scripts/seed_bigquery.py

The dataset and tables are dropped + recreated on every run (idempotent).
"""
from __future__ import annotations

import sys
from pathlib import Path

from google.api_core.exceptions import NotFound
from google.cloud import bigquery

# Make `src` importable when running as `python scripts/seed_bigquery.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import settings  # noqa: E402

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "bigquery"


ORDERS_SCHEMA = [
    bigquery.SchemaField("order_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("supplier_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("product_name", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("category", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("quantity", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("unit_price", "FLOAT64", mode="REQUIRED"),
    bigquery.SchemaField("order_date", "DATE", mode="REQUIRED"),
    bigquery.SchemaField("delivery_date", "DATE", mode="NULLABLE"),
    bigquery.SchemaField("status", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("warehouse_region", "STRING", mode="REQUIRED"),
]

SUPPLIERS_SCHEMA = [
    bigquery.SchemaField("supplier_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("supplier_name", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("country", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("compliance_tier", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("avg_lead_time_days", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("defect_rate_pct", "FLOAT64", mode="REQUIRED"),
    bigquery.SchemaField("contract_expiry", "DATE", mode="REQUIRED"),
]

INVENTORY_SCHEMA = [
    bigquery.SchemaField("snapshot_date", "DATE", mode="REQUIRED"),
    bigquery.SchemaField("product_name", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("warehouse_region", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("quantity_on_hand", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("reorder_point", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("days_of_supply", "FLOAT64", mode="REQUIRED"),
]

TABLES = [
    ("orders", "orders.csv", ORDERS_SCHEMA),
    ("suppliers", "suppliers.csv", SUPPLIERS_SCHEMA),
    ("inventory_snapshots", "inventory_snapshots.csv", INVENTORY_SCHEMA),
]


def ensure_dataset(client: bigquery.Client, dataset_id: str, location: str) -> None:
    """Drop-if-exists + recreate dataset to keep this script idempotent."""
    ref = bigquery.DatasetReference(client.project, dataset_id)
    try:
        client.get_dataset(ref)
        print(f"  dataset {dataset_id} exists -> deleting (with contents)")
        client.delete_dataset(ref, delete_contents=True, not_found_ok=True)
    except NotFound:
        pass
    ds = bigquery.Dataset(ref)
    ds.location = location
    ds.description = "MedSupply Corp ops data (dev) — seeded by scripts/seed_bigquery.py"
    client.create_dataset(ds, exists_ok=False)
    print(f"  dataset {dataset_id} created in {location}")


def load_table(
    client: bigquery.Client,
    dataset_id: str,
    table_name: str,
    csv_path: Path,
    schema: list[bigquery.SchemaField],
) -> int:
    """Load a single CSV into a typed table; return row count."""
    table_ref = bigquery.TableReference(
        bigquery.DatasetReference(client.project, dataset_id), table_name
    )
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        allow_quoted_newlines=True,
    )
    with csv_path.open("rb") as fh:
        job = client.load_table_from_file(fh, table_ref, job_config=job_config)
    job.result()  # wait for completion
    table = client.get_table(table_ref)
    return int(table.num_rows)


def main() -> int:
    project = settings.gcp_project
    dataset_id = settings.bq_dataset
    location = settings.bq_location

    print(f"BigQuery seed -> project={project} dataset={dataset_id} location={location}")
    if not DATA_DIR.is_dir():
        print(f"ERROR: data directory not found at {DATA_DIR}", file=sys.stderr)
        return 1

    client = bigquery.Client(project=project, location=location)

    print("Ensuring dataset...")
    ensure_dataset(client, dataset_id, location)

    print("Loading tables:")
    counts: dict[str, int] = {}
    for table_name, csv_filename, schema in TABLES:
        csv_path = DATA_DIR / csv_filename
        if not csv_path.is_file():
            print(f"ERROR: missing CSV {csv_path}", file=sys.stderr)
            return 1
        n = load_table(client, dataset_id, table_name, csv_path, schema)
        counts[table_name] = n
        print(f"  {table_name}: {n} rows  <- {csv_filename}")

    print("\nDone.")
    print(
        "  orders:               {orders}\n"
        "  suppliers:            {suppliers}\n"
        "  inventory_snapshots:  {inventory_snapshots}".format(**counts)
    )

    expected = {"orders": 500, "suppliers": 20, "inventory_snapshots": 1200}
    mismatches = [
        (t, counts[t], expected[t]) for t in expected if counts[t] != expected[t]
    ]
    if mismatches:
        print("\nWARNING: row counts do not match expected counts:", file=sys.stderr)
        for t, got, want in mismatches:
            print(f"  {t}: got {got}, expected {want}", file=sys.stderr)
        return 2
    print("Row counts match expected counts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
