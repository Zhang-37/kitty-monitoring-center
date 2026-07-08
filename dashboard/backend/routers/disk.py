from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Query

from database import db_cursor
from sql_expr import D_MOD, D_VALUE, M_DESC, M_MOD, M_TYPE, P_MOD, P_VALUE, as_col

router = APIRouter(prefix="/api/disk", tags=["disk"])

DISK_UTIL_ALERT_THRESHOLD = 85.0
TS_LABEL_D = "FROM_UNIXTIME(d.ts / 1000)"
TS_LABEL_P = "FROM_UNIXTIME(p.ts / 1000)"


@router.get("/top10")
def get_top10():
    with db_cursor() as cur:
        cur.execute(f"""
            SELECT
                h.hostname,
                {D_MOD} {as_col('mod')},
                {M_DESC} AS metric_desc,
                COUNT(DISTINCT FLOOR(d.ts / 3600000) * 3600000) AS hours,
                COUNT(*) AS total_samples,
                ROUND(AVG({D_VALUE}), 2) AS avg_value
            FROM disk_tsar d
            JOIN host_detail h ON d.hostid = h.hostid
            JOIN mod_detail m ON {D_MOD} = {M_MOD} AND d.`type` = {M_TYPE}
            GROUP BY h.hostname, {D_MOD}, {M_DESC}
            ORDER BY total_samples DESC
            LIMIT 10
        """)
        return [dict(row) for row in cur.fetchall()]


@router.get("/alerts")
def get_alerts(
    threshold: Annotated[float, Query()] = DISK_UTIL_ALERT_THRESHOLD,
    mod: Annotated[Optional[str], Query()] = None,
    limit: Annotated[int, Query(le=100)] = 20,
):
    sql = f"""
        SELECT
            h.hostid,
            h.hostname,
            h.`owner`,
            h.location1,
            {D_MOD} {as_col('mod')},
            {M_DESC} AS metric_desc,
            m.unit,
            {TS_LABEL_D} AS time_label,
            ROUND({D_VALUE}, 2) {as_col('value')}
        FROM disk_tsar d
        JOIN host_detail h ON d.hostid = h.hostid
        JOIN mod_detail m ON {D_MOD} = {M_MOD} AND d.`type` = {M_TYPE}
        WHERE {D_MOD} LIKE '%%_util' AND {D_VALUE} >= %s
    """
    params: list = [threshold]
    if mod:
        sql += f" AND {D_MOD} = %s"
        params.append(mod)
    sql += f" ORDER BY {D_VALUE} DESC LIMIT %s"
    params.append(limit)

    with db_cursor() as cur:
        cur.execute(sql, params)
        rows = [dict(row) for row in cur.fetchall()]

    for row in rows:
        row["time_label"] = str(row["time_label"])
    return rows


@router.get("/cpu-alerts")
def get_cpu_alerts(
    threshold: Annotated[float, Query()] = 80.0,
    limit: Annotated[int, Query(le=100)] = 20,
):
    with db_cursor() as cur:
        cur.execute(f"""
            SELECT
                h.hostid,
                h.hostname,
                h.`owner`,
                h.location1,
                {TS_LABEL_P} AS time_label,
                ROUND({P_VALUE}, 2) {as_col('value')}
            FROM pref_tsar p
            JOIN host_detail h ON p.hostid = h.hostid
            WHERE {P_MOD} = 'cpu_usage' AND {P_VALUE} >= %s
            ORDER BY {P_VALUE} DESC
            LIMIT %s
        """, (threshold, limit))
        rows = [dict(row) for row in cur.fetchall()]

    for row in rows:
        row["time_label"] = str(row["time_label"])
    return rows
