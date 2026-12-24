import json
import os
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

import duckdb

from .model import panel, score, simulate

FILE = Path("data/tlc/green.parquet")
DIGEST = "1512a953bed564ac68dcb622827424dfb4f68ad93c2a4572e50ef6ab0b09c1ad"


def acquire(url: str) -> None:
    if not FILE.exists():
        FILE.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=60) as response:
            raw = response.read()
        if sha256(raw).hexdigest() != DIGEST:
            raise ValueError("Source changed")
        FILE.write_bytes(raw)
    if sha256(FILE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Corrupt input")


def spark_rows(sql: str) -> list:
    if not os.getenv("JAVA_HOME"):
        import jdk4py

        os.environ["JAVA_HOME"] = str(jdk4py.JAVA_HOME)
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.master("local[2]")
        .appName("pickup")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    try:
        spark.read.parquet(FILE.resolve().as_posix()).createOrReplaceTempView("trips")
        return [
            (z, datetime.fromisoformat(t), n)
            for z, t, n in spark.sql(sql)
            .selectExpr("zone", "cast(slot as string)", "pickups")
            .collect()
        ]
    finally:
        spark.stop()


def run() -> None:
    cfg = json.loads(Path("config/run.json").read_text())
    acquire(cfg["url"])
    sql = Path("sql/hourly.sql").read_text()
    con = duckdb.connect()
    con.read_parquet(str(FILE)).create_view("trips")
    schema = {r[0]: r[1] for r in con.sql("describe trips").fetchall()}
    if (
        schema["PULocationID"] not in ("INTEGER", "BIGINT")
        or schema["lpep_pickup_datetime"] != "TIMESTAMP"
    ):
        raise ValueError(schema)
    raw = con.sql("select count(*) from trips").fetchone()[0]
    rows = con.sql(sql).fetchall()
    accepted = sum(n for _, _, n in rows)
    if not 0.95 * raw <= accepted <= raw:
        raise ValueError("Unexpected rejection rate")
    x = panel(rows, cfg["zones"])
    report = {
        "raw": raw,
        "accepted": accepted,
        "excluded": raw - accepted,
        "groups": len(rows),
        "schema": schema,
        "sha256": DIGEST,
        "zones": {z: sum(v) for z, v in x.items()},
        "hourly": [sum(sum(v[h::24]) for v in x.values()) for h in range(24)],
        "spark_equal": None,
    }
    for name, a, b in [("validation", 408, 576), ("test", 576, 744)]:
        report[name] = {lag: score(x, a, b, lag) for lag in (24, 168)}
    supply = simulate(
        cfg["seed"], cfg["drivers_per_zone"], cfg["activation"], 168 * len(x)
    )
    report["synthetic_mean"] = sum(supply) / len(supply)
    report["synthetic_sample"] = supply[:24]
    dest = Path("reports/results.json")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(report, indent=2))
    print(
        json.dumps(
            dict(
                event="local",
                timestamp=datetime.now(UTC).isoformat(),
                **report["test"][24],
            )
        ),
        flush=True,
    )
    if rows != spark_rows(sql):
        raise ValueError("Spark mismatch")
    report["spark_equal"] = True
    dest.write_text(json.dumps(report, indent=2))
    print(json.dumps({"event": "parity", "groups": len(rows)}))


if __name__ == "__main__":
    run()
