from __future__ import annotations

from fastapi import APIRouter

from database import db_cursor
from sql_expr import C_MOD, C_VALUE

router = APIRouter(prefix="/api", tags=["summary"])

CPU_ALERT_THRESHOLD = 80.0
DISK_UTIL_ALERT_THRESHOLD = 85.0


@router.get("/summary")
def get_summary():
    with db_cursor() as cur:
        cur.execute("SELECT COUNT(*) AS cnt FROM host_detail")
        host_count = cur.fetchone()["cnt"]

        cur.execute("SELECT COUNT(*) AS cnt FROM mod_detail")
        mod_count = cur.fetchone()["cnt"]

        cur.execute("SELECT COUNT(*) AS cnt FROM pref_tsar")
        pref_count = cur.fetchone()["cnt"]

        cur.execute("SELECT COUNT(*) AS cnt FROM disk_tsar")
        disk_count = cur.fetchone()["cnt"]

        cur.execute("""
            SELECT
                FROM_UNIXTIME(MIN(ts) / 1000) AS pref_start,
                FROM_UNIXTIME(MAX(ts) / 1000) AS pref_end
            FROM pref_tsar
        """)
        pref_range = dict(cur.fetchone())

        cur.execute("""
            SELECT
                FROM_UNIXTIME(MIN(ts) / 1000) AS disk_start,
                FROM_UNIXTIME(MAX(ts) / 1000) AS disk_end
            FROM disk_tsar
        """)
        disk_range = dict(cur.fetchone())

        cur.execute(f"""
            SELECT COUNT(*) AS cnt FROM pref_tsar
            WHERE {C_MOD} = 'cpu_usage' AND {C_VALUE} >= %s
        """, (CPU_ALERT_THRESHOLD,))
        cpu_alerts = cur.fetchone()["cnt"]

        cur.execute(f"""
            SELECT COUNT(*) AS cnt FROM disk_tsar
            WHERE {C_MOD} LIKE '%%_util' AND {C_VALUE} >= %s
        """, (DISK_UTIL_ALERT_THRESHOLD,))
        disk_alerts = cur.fetchone()["cnt"]

    return {
        "title": "Kitty服务器监控中心",
        "host_count": host_count,
        "mod_count": mod_count,
        "pref_count": pref_count,
        "disk_count": disk_count,
        "total_records": pref_count + disk_count,
        "pref_range": pref_range,
        "disk_range": disk_range,
        "cpu_alert_threshold": CPU_ALERT_THRESHOLD,
        "disk_util_alert_threshold": DISK_UTIL_ALERT_THRESHOLD,
        "cpu_alert_count": cpu_alerts,
        "disk_alert_count": disk_alerts,
    }


@router.get("/granularity")
def get_granularity():
    return {
        "pref_tsar": {
            "min_granularity_ms": 3600000,
            "label": "小时",
            "can_aggregate_daily": True,
            "description": "系统性能指标，1小时/次，可汇总为天",
        },
        "disk_tsar": {
            "min_granularity_ms": 300000,
            "label": "5分钟",
            "can_aggregate_daily": False,
            "description": "磁盘I/O稀疏单点采样，仅做小时汇总",
        },
    }
