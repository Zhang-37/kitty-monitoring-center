"""
MySQL 建库、建表、从 dashboard/src/data/*.dat 导入全量数据。
用法:
  cd dashboard/backend
  python setup_mysql.py
"""
from __future__ import annotations

from pathlib import Path

import pymysql
from dotenv import load_dotenv

from config import load_config

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "src" / "data"

CREATE_DATABASE_SQL = "CREATE DATABASE IF NOT EXISTS `{db}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"

CREATE_TABLES_SQL = """
DROP TABLE IF EXISTS pref_tsar;
DROP TABLE IF EXISTS disk_tsar;
DROP TABLE IF EXISTS host_detail;
DROP TABLE IF EXISTS mod_detail;

CREATE TABLE host_detail (
    hostid   VARCHAR(32)  PRIMARY KEY,
    hostname VARCHAR(128) NOT NULL,
    owner    VARCHAR(64),
    model    VARCHAR(64),
    location1 VARCHAR(32),
    location2 VARCHAR(32)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE mod_detail (
    `mod`   VARCHAR(64) PRIMARY KEY,
    `type`  VARCHAR(16) NOT NULL,
    `desc`  VARCHAR(128),
    unit    VARCHAR(32),
    tag     VARCHAR(64)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE pref_tsar (
    ts      BIGINT       NOT NULL,
    hostid  VARCHAR(32)  NOT NULL,
    `type`  VARCHAR(16)  NOT NULL,
    `mod`   VARCHAR(64)  NOT NULL,
    `value` DOUBLE,
    tag     VARCHAR(64),
    INDEX idx_pref_host_ts (hostid, ts),
    INDEX idx_pref_mod_ts (`mod`, ts)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE disk_tsar (
    ts      BIGINT       NOT NULL,
    hostid  VARCHAR(32)  NOT NULL,
    `type`  VARCHAR(16)  NOT NULL,
    `mod`   VARCHAR(64)  NOT NULL,
    `value` DOUBLE,
    tag     VARCHAR(64),
    INDEX idx_disk_host_ts (hostid, ts),
    INDEX idx_disk_mod_ts (`mod`, ts)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


def import_tsv(conn: pymysql.connections.Connection, table: str, filepath: Path) -> int:
    reserved = {"mod", "type", "desc", "value"}
    with filepath.open(encoding="utf-8") as f:
        header = f.readline().strip().split("\t")
        cols = ", ".join(f"`{c}`" if c in reserved else c for c in header)
        placeholders = ", ".join(["%s"] * len(header))
        sql = f"INSERT INTO {table} ({cols}) VALUES ({placeholders})"
        rows = []
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            if table in ("pref_tsar", "disk_tsar"):
                parts[0] = int(parts[0])
                parts[4] = float(parts[4]) if parts[4] else None
            rows.append(parts)

    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    conn.commit()
    return len(rows)


def main() -> None:
    cfg = load_config()
    print(f"连接 MySQL {cfg.host}:{cfg.port} ...")

    conn = pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        charset=cfg.charset,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(CREATE_DATABASE_SQL.format(db=cfg.database))
        conn.commit()
        print(f"1. 数据库 {cfg.database} 已就绪")
    finally:
        conn.close()

    conn = pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
        charset=cfg.charset,
    )
    try:
        print("2. 建表...")
        with conn.cursor() as cur:
            for stmt in CREATE_TABLES_SQL.strip().split(";"):
                stmt = stmt.strip()
                if stmt:
                    cur.execute(stmt)
        conn.commit()

        print("3. 导入全量数据...")
        files = {
            "host_detail": DATA_DIR / "host_detail.dat",
            "mod_detail": DATA_DIR / "mod_detail.dat",
            "pref_tsar": DATA_DIR / "pref_tsar.dat",
            "disk_tsar": DATA_DIR / "disk_tsar.dat",
        }
        for table, path in files.items():
            n = import_tsv(conn, table, path)
            print(f"  {table}: {n} 行")

        with conn.cursor() as cur:
            for table in files:
                cur.execute(f"SELECT COUNT(*) AS cnt FROM {table}")
                print(f"  校验 {table}: {cur.fetchone()[0]} 行")

        print(f"\n完成。MySQL 数据库: {cfg.database}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
