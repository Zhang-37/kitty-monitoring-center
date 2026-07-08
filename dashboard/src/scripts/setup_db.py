"""
SQLite 全量建表、导入、查询导出。
结果写入三个主题目录（CSV 全量 + 文本摘要）。
"""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DB_PATH = ROOT_DIR / "scripts" / "monitoring.db"

ER_DIR = ROOT_DIR / "01_er_relations"
TS_DIR = ROOT_DIR / "02_timestamp_parse"
HOURLY_DIR = ROOT_DIR / "03_hourly_aggregate"


def create_tables(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        DROP TABLE IF EXISTS pref_tsar;
        DROP TABLE IF EXISTS disk_tsar;
        DROP TABLE IF EXISTS host_detail;
        DROP TABLE IF EXISTS mod_detail;

        CREATE TABLE host_detail (
            hostid TEXT PRIMARY KEY, hostname TEXT NOT NULL,
            owner TEXT, model TEXT, location1 TEXT, location2 TEXT
        );
        CREATE TABLE mod_detail (
            mod TEXT PRIMARY KEY, type TEXT NOT NULL,
            desc TEXT, unit TEXT, tag TEXT
        );
        CREATE TABLE pref_tsar (
            ts INTEGER NOT NULL, hostid TEXT NOT NULL, type TEXT NOT NULL,
            mod TEXT NOT NULL, value REAL, tag TEXT,
            FOREIGN KEY (hostid) REFERENCES host_detail(hostid),
            FOREIGN KEY (mod) REFERENCES mod_detail(mod)
        );
        CREATE TABLE disk_tsar (
            ts INTEGER NOT NULL, hostid TEXT NOT NULL, type TEXT NOT NULL,
            mod TEXT NOT NULL, value REAL, tag TEXT,
            FOREIGN KEY (hostid) REFERENCES host_detail(hostid),
            FOREIGN KEY (mod) REFERENCES mod_detail(mod)
        );
        CREATE INDEX idx_pref_host_ts ON pref_tsar(hostid, ts);
        CREATE INDEX idx_pref_mod_ts  ON pref_tsar(mod, ts);
        CREATE INDEX idx_disk_host_ts ON disk_tsar(hostid, ts);
        CREATE INDEX idx_disk_mod_ts  ON disk_tsar(mod, ts);
    """)


def import_tsv(conn: sqlite3.Connection, table: str, filepath: Path) -> int:
    with filepath.open(encoding="utf-8") as f:
        header = f.readline().strip().split("\t")
        placeholders = ", ".join("?" * len(header))
        sql = f"INSERT INTO {table} ({', '.join(header)}) VALUES ({placeholders})"
        rows = [line.strip().split("\t") for line in f if line.strip()]
        conn.executemany(sql, rows)
        return len(rows)


def export_csv(conn: sqlite3.Connection, sql: str, outfile: Path, title: str) -> int:
    cur = conn.execute(sql)
    columns = [d[0] for d in cur.description]
    rows = cur.fetchall()
    outfile.parent.mkdir(parents=True, exist_ok=True)
    with outfile.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(rows)
    print(f"  -> {outfile.relative_to(ROOT_DIR)} ({len(rows)} 行)")
    return len(rows)


def save_summary(conn: sqlite3.Connection, sql: str, outfile: Path, title: str, preview: int = 20) -> None:
    cur = conn.execute(sql)
    columns = [d[0] for d in cur.description]
    rows = cur.fetchall()
    lines = [f"# {title}", f"# 全量共 {len(rows)} 行，以下为前 {min(preview, len(rows))} 行", ""]
    lines.append("\t".join(columns))
    for row in rows[:preview]:
        lines.append("\t".join(str(v) if v is not None else "" for v in row))
    outfile.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    for d in (ER_DIR, TS_DIR, HOURLY_DIR):
        d.mkdir(parents=True, exist_ok=True)

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        print("1. 建表...")
        create_tables(conn)

        print("2. 导入全量数据...")
        counts = {
            "host_detail": import_tsv(conn, "host_detail", DATA_DIR / "host_detail.dat"),
            "mod_detail":  import_tsv(conn, "mod_detail",  DATA_DIR / "mod_detail.dat"),
            "pref_tsar":   import_tsv(conn, "pref_tsar",   DATA_DIR / "pref_tsar.dat"),
            "disk_tsar":   import_tsv(conn, "disk_tsar",   DATA_DIR / "disk_tsar.dat"),
        }
        conn.commit()
        for name, n in counts.items():
            print(f"  {name}: {n} 行")

        print("3. 全量 SQL 导出...")

        export_csv(conn, """
            SELECT h.hostid, h.hostname, h.owner, h.location1,
                   m.mod, m.type, m.desc, m.unit,
                   COUNT(p.ts) AS sample_count,
                   MIN(p.ts) AS first_ts, MAX(p.ts) AS last_ts
            FROM host_detail h
            JOIN pref_tsar p ON h.hostid = p.hostid
            JOIN mod_detail m ON p.mod = m.mod AND p.type = m.type
            GROUP BY h.hostid, m.mod
            ORDER BY h.hostid, m.mod
        """, ER_DIR / "sql_join_pref_full.csv", "pref ER联查全量")

        export_csv(conn, """
            SELECT h.hostid, h.hostname, h.owner, h.location1,
                   m.mod, m.type, m.desc, m.unit,
                   COUNT(d.ts) AS sample_count,
                   MIN(d.ts) AS first_ts, MAX(d.ts) AS last_ts
            FROM host_detail h
            JOIN disk_tsar d ON h.hostid = d.hostid
            JOIN mod_detail m ON d.mod = m.mod AND d.type = m.type
            GROUP BY h.hostid, m.mod
            ORDER BY h.hostid, m.mod
        """, ER_DIR / "sql_join_disk_full.csv", "disk ER联查全量")

        export_csv(conn, """
            SELECT ts,
                   datetime(ts / 1000, 'unixepoch', 'localtime') AS local_time,
                   hostid, type, mod, value, tag
            FROM pref_tsar ORDER BY ts, hostid, mod
        """, TS_DIR / "sql_pref_full_parsed.csv", "pref 全量时间戳解析")

        export_csv(conn, """
            SELECT ts,
                   datetime(ts / 1000, 'unixepoch', 'localtime') AS local_time,
                   hostid, type, mod, value, tag
            FROM disk_tsar ORDER BY ts, hostid, mod
        """, TS_DIR / "sql_disk_full_parsed.csv", "disk 全量时间戳解析")

        export_csv(conn, """
            SELECT datetime((ts / 3600000) * 3600000 / 1000, 'unixepoch', 'localtime') AS hour_label,
                   hostid, type, mod,
                   ROUND(AVG(value), 4) AS avg_value,
                   ROUND(MAX(value), 4) AS max_value,
                   ROUND(MIN(value), 4) AS min_value,
                   COUNT(*) AS sample_cnt
            FROM pref_tsar
            GROUP BY (ts / 3600000) * 3600000, hostid, mod
            ORDER BY hour_label, hostid, mod
        """, HOURLY_DIR / "sql_hourly_pref_all.csv", "pref 全量小时汇总")

        export_csv(conn, """
            SELECT datetime((ts / 3600000) * 3600000 / 1000, 'unixepoch', 'localtime') AS hour_label,
                   hostid, type, mod,
                   ROUND(AVG(value), 4) AS avg_value,
                   ROUND(MAX(value), 4) AS max_value,
                   ROUND(MIN(value), 4) AS min_value,
                   COUNT(*) AS sample_cnt
            FROM disk_tsar
            GROUP BY (ts / 3600000) * 3600000, hostid, mod
            ORDER BY hour_label, hostid, mod
        """, HOURLY_DIR / "sql_hourly_disk_all.csv", "disk 全量小时汇总")

        export_csv(conn, """
            WITH hourly AS (
                SELECT (ts / 3600000) * 3600000 AS hour_ts,
                       hostid, type, mod,
                       AVG(value) AS avg_value,
                       MAX(value) AS max_value,
                       MIN(value) AS min_value,
                       COUNT(*) AS sample_cnt
                FROM pref_tsar
                GROUP BY (ts / 3600000) * 3600000, hostid, mod
            )
            SELECT datetime(((hour_ts / 86400000) * 86400000) / 1000, 'unixepoch', 'localtime') AS day_label,
                   hostid, type, mod,
                   ROUND(AVG(avg_value), 4) AS avg_value,
                   ROUND(MAX(max_value), 4) AS max_value,
                   ROUND(MIN(min_value), 4) AS min_value,
                   SUM(sample_cnt) AS sample_cnt,
                   COUNT(*) AS hour_cnt
            FROM hourly
            GROUP BY (hour_ts / 86400000) * 86400000, hostid, mod
            ORDER BY day_label, hostid, mod
        """, HOURLY_DIR / "sql_daily_pref_all.csv", "pref 小时→天 全量汇总")

        save_summary(conn, """
            SELECT hour_label, hostname, owner, ROUND(avg_cpu,2) AS avg_cpu,
                   ROUND(max_cpu,2) AS max_cpu, sample_cnt
            FROM (
                SELECT datetime((p.ts/3600000)*3600000/1000,'unixepoch','localtime') AS hour_label,
                       h.hostname, h.owner,
                       AVG(p.value) AS avg_cpu, MAX(p.value) AS max_cpu,
                       COUNT(*) AS sample_cnt
                FROM pref_tsar p JOIN host_detail h ON p.hostid=h.hostid
                WHERE p.mod='cpu_usage'
                GROUP BY (p.ts/3600000)*3600000, p.hostid
            ) ORDER BY hour_label, hostname
        """, HOURLY_DIR / "sql_all_hosts_cpu_preview.txt", "全主机CPU小时汇总预览", 30)

        print(f"\n完成。数据库: scripts/monitoring.db")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
