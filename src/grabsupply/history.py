"""Incremental acquisition with per-file validation."""

import json
import os
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import sleep
from urllib.request import urlopen

import duckdb

from .pipeline import DIGEST, FILE

MANIFEST = Path("reports/months.json")
ZONES = (41, 74, 75, 166)


def download(path: Path, url: str) -> None:
    for attempt in range(3):
        try:
            with urlopen(url, timeout=60) as response:
                data = response.read()
            if not data.startswith(b"PAR1") or not data.endswith(b"PAR1"):
                raise ValueError("Incomplete Parquet")
            temp = path.with_suffix(".part")
            temp.write_bytes(data)
            temp.replace(path)
            return
        except (OSError, ValueError):
            if attempt == 2:
                raise
            sleep(2**attempt)


def prepare() -> tuple[list, dict]:
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    db = duckdb.connect()
    FILE.parent.mkdir(exist_ok=True, parents=True)
    sources = []
    panel = {}
    for m in range(1, 13):
        key = f"2024-{m:02}"
        url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/green_tripdata_{key}.parquet"
        path = FILE if m == 1 else FILE.parent / f"{key}.parquet"
        if not path.exists():
            download(path, url)
        digest = sha256(path.read_bytes()).hexdigest()
        if (m == 1 and digest != DIGEST) or (
            key in manifest and digest != manifest[key]["sha256"]
        ):
            raise ValueError(f"Review checksum {key}")
        end = datetime(2024 + m // 12, m % 12 + 1, 1)
        sql = (
            Path("sql/month.sql")
            .read_text()
            .format(start=key + "-01 00:00:00", end=str(end))
        )
        db.read_parquet(str(path)).create_view("trips", replace=True)
        schema = {r[0]: r[1] for r in db.sql("describe trips").fetchall()}
        if (
            schema["PULocationID"] not in ("BIGINT", "INTEGER")
            or schema["lpep_pickup_datetime"] != "TIMESTAMP"
        ):
            raise ValueError(schema)
        raw = db.sql("select count(*) from trips").fetchone()[0]
        rows = db.sql(sql).fetchall()
        accepted = sum(n for _, _, n in rows)
        daily = {t.day for _, t, _ in rows}
        if (
            not raw
            or accepted < 0.95 * raw
            or len(daily) != (end - datetime(2024, m, 1)).days
        ):
            raise ValueError(key)
        selected = {(z, str(t)): n for z, t, n in rows if z in ZONES}
        if {z for z, t in selected} != set(ZONES):
            raise ValueError("missing zone")
        panel.update(selected)
        sources.append((path, sql))
        manifest[key] = {
            "url": url,
            "sha256": digest,
            "download_utc": manifest.get(key, {}).get(
                "download_utc",
                datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat(),
            ),
            "schema": schema,
            "raw": raw,
            "accepted": accepted,
            "excluded": raw - accepted,
            "days": len(daily),
            "selected": sum(selected.values()),
        }
        if not MANIFEST.exists() or json.loads(MANIFEST.read_text()) != manifest:
            tmp = MANIFEST.with_suffix(".tmp")
            tmp.write_text(json.dumps(manifest, indent=2))
            tmp.replace(MANIFEST)
        print(json.dumps({"month": key, "raw": raw, "accepted": accepted}), flush=True)
    return sources, panel


def verify() -> None:
    import jdk4py
    from pyspark.sql import SparkSession

    os.environ.setdefault("JAVA_HOME", str(jdk4py.JAVA_HOME))
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    sources, panel = prepare()
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("year")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    checked = {}
    try:
        for path, sql in sources:
            spark.read.parquet(path.resolve().as_posix()).createOrReplaceTempView(
                "trips"
            )
            grouped = spark.sql(sql).where("zone in (41,74,75,166)")
            checked.update(
                {
                    (z, t): n
                    for z, t, n in grouped.selectExpr(
                        "zone", "cast(slot as string)", "pickups"
                    ).collect()
                }
            )
    finally:
        spark.stop()
    if checked != panel:
        raise ValueError("Spark mismatch")
    info = {
        "groups": len(panel),
        "spark_equal": True,
        "manifest": sha256(MANIFEST.read_bytes()).hexdigest(),
    }
    Path("reports/parity.json").write_text(json.dumps(info, indent=2))
    print(info)


if __name__ == "__main__":
    verify()
