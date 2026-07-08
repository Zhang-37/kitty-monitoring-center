from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException, Query

from database import db_cursor
from sql_expr import C_DESC, C_MOD, C_TYPE, C_VALUE, DAY_LABEL_FROM_HOUR, HOUR_LABEL, P_MOD, P_VALUE, as_col

router = APIRouter(prefix="/api/pref", tags=["pref"])

DEFAULT_HOST_METRICS = ["cpu_usage", "mem_used", "net_in", "load1"]


@router.get("/heatmap")
def get_heatmap(
    mod: Annotated[str, Query()] = "cpu_usage",
    location: Annotated[Optional[str], Query()] = None,
):
    host_filter = ""
    params: list = [mod]
    if location:
        host_filter = " AND h.location1 = %s"
        params.append(location)

    with db_cursor() as cur:
        cur.execute(f"""
            SELECT DISTINCT {HOUR_LABEL} AS hour_label
            FROM pref_tsar p
            JOIN host_detail h ON p.hostid = h.hostid
            WHERE {P_MOD} = %s{host_filter}
            ORDER BY hour_label
        """, params)
        hours = [str(row["hour_label"]) for row in cur.fetchall()]

        cur.execute(f"""
            SELECT DISTINCT h.hostid, h.hostname
            FROM pref_tsar p
            JOIN host_detail h ON p.hostid = h.hostid
            WHERE {P_MOD} = %s{host_filter}
            ORDER BY h.hostid
        """, params)
        hosts = [dict(row) for row in cur.fetchall()]

        cur.execute(f"""
            SELECT
                h.hostid,
                h.hostname,
                {HOUR_LABEL} AS hour_label,
                ROUND({P_VALUE}, 2) {as_col('value')}
            FROM pref_tsar p
            JOIN host_detail h ON p.hostid = h.hostid
            WHERE {P_MOD} = %s{host_filter}
            ORDER BY h.hostid, hour_label
        """, params)
        rows = [dict(row) for row in cur.fetchall()]

    for row in rows:
        row["hour_label"] = str(row["hour_label"])

    data = [[r["value"] for r in rows if r["hostid"] == h["hostid"]] for h in hosts]
    return {
        "mod": mod,
        "hours": hours,
        "hosts": [h["hostname"] for h in hosts],
        "hostids": [h["hostid"] for h in hosts],
        "data": data,
    }


@router.get("/trend")
def get_trend(
    mod: Annotated[str, Query()] = "cpu_usage",
    granularity: Annotated[str, Query()] = "hour",
    hosts: Annotated[Optional[str], Query()] = None,
    location: Annotated[Optional[str], Query()] = None,
):
    host_list: list[str] = []
    if hosts:
        host_list = [h.strip() for h in hosts.split(",") if h.strip()]

    if granularity == "day":
        sql = f"""
            WITH hourly AS (
                SELECT FLOOR(ts / 3600000) * 3600000 AS hour_ts, hostid, {C_MOD},
                       AVG({C_VALUE}) AS avg_value, MAX({C_VALUE}) AS max_value
                FROM pref_tsar
                WHERE {C_MOD} = %s
                GROUP BY hour_ts, hostid, {C_MOD}
            )
            SELECT
                h.hostid, h.hostname, h.`owner`,
                {DAY_LABEL_FROM_HOUR} AS time_label,
                ROUND(AVG(hourly.avg_value), 2) AS avg_value,
                ROUND(MAX(hourly.max_value), 2) AS max_value
            FROM hourly
            JOIN host_detail h ON hourly.hostid = h.hostid
            WHERE hourly.`mod` = %s
        """
        params: list = [mod, mod]
    else:
        sql = f"""
            SELECT
                h.hostid, h.hostname, h.`owner`,
                {HOUR_LABEL} AS time_label,
                ROUND({P_VALUE}, 2) AS avg_value,
                ROUND({P_VALUE}, 2) AS max_value
            FROM pref_tsar p
            JOIN host_detail h ON p.hostid = h.hostid
            WHERE {P_MOD} = %s
        """
        params = [mod]

    if host_list:
        placeholders = ",".join(["%s"] * len(host_list))
        sql += f" AND h.hostid IN ({placeholders})"
        params.extend(host_list)
    if location:
        sql += " AND h.location1 = %s"
        params.append(location)

    if granularity == "day":
        sql += " GROUP BY FLOOR(hour_ts / 86400000) * 86400000, h.hostid ORDER BY time_label, h.hostid"
    else:
        sql += " ORDER BY time_label, h.hostid"

    with db_cursor() as cur:
        cur.execute(sql, params)
        rows = [dict(row) for row in cur.fetchall()]

    series_map: dict[str, dict] = {}
    times: list[str] = []
    for row in rows:
        t = str(row["time_label"])
        if t not in times:
            times.append(t)
        key = row["hostid"]
        if key not in series_map:
            series_map[key] = {
                "hostid": row["hostid"],
                "hostname": row["hostname"],
                "owner": row["owner"],
                "values": {},
            }
        series_map[key]["values"][t] = row["avg_value"]

    series = []
    for info in series_map.values():
        series.append({
            "hostid": info["hostid"],
            "hostname": info["hostname"],
            "owner": info["owner"],
            "data": [info["values"].get(t) for t in times],
        })

    return {"mod": mod, "granularity": granularity, "times": times, "series": series}


@router.get("/host/{hostid}")
def get_host_metrics(
    hostid: str,
    mods: Annotated[Optional[str], Query()] = None,
    granularity: Annotated[str, Query()] = "hour",
):
    mod_list = [m.strip() for m in mods.split(",")] if mods else DEFAULT_HOST_METRICS

    with db_cursor() as cur:
        cur.execute("SELECT * FROM host_detail WHERE hostid = %s", (hostid,))
        host = cur.fetchone()
        if not host:
            raise HTTPException(status_code=404, detail=f"主机 {hostid} 不存在")
        host = dict(host)

        result = {"host": host, "granularity": granularity, "metrics": []}

        for mod in mod_list:
            cur.execute(
                f"SELECT {C_DESC} AS `desc`, unit FROM mod_detail WHERE {C_MOD} = %s AND {C_TYPE} = 'pref'",
                (mod,),
            )
            meta = cur.fetchone()
            if not meta:
                continue
            meta = dict(meta)

            if granularity == "day":
                cur.execute(f"""
                    WITH hourly AS (
                        SELECT FLOOR(ts / 3600000) * 3600000 AS hour_ts, AVG({C_VALUE}) AS avg_value
                        FROM pref_tsar
                        WHERE hostid = %s AND {C_MOD} = %s
                        GROUP BY hour_ts
                    )
                    SELECT
                        {DAY_LABEL_FROM_HOUR} AS time_label,
                        ROUND(AVG(avg_value), 2) {as_col('value')}
                    FROM hourly
                    GROUP BY FLOOR(hour_ts / 86400000) * 86400000
                    ORDER BY time_label
                """, (hostid, mod))
            else:
                cur.execute(f"""
                    SELECT
                        {HOUR_LABEL} AS time_label,
                        ROUND({C_VALUE}, 2) {as_col('value')}
                    FROM pref_tsar
                    WHERE hostid = %s AND {C_MOD} = %s
                    ORDER BY ts
                """, (hostid, mod))

            points = [dict(row) for row in cur.fetchall()]
            result["metrics"].append({
                "mod": mod,
                "desc": meta["desc"],
                "unit": meta["unit"],
                "times": [str(p["time_label"]) for p in points],
                "values": [p["value"] for p in points],
            })

    return result


@router.get("/sparkline/{hostid}")
def get_sparkline(
    hostid: str,
    mod: Annotated[str, Query()] = "cpu_usage",
):
    with db_cursor() as cur:
        cur.execute(f"""
            SELECT
                {HOUR_LABEL} AS time_label,
                ROUND({C_VALUE}, 2) {as_col('value')}
            FROM pref_tsar
            WHERE hostid = %s AND {C_MOD} = %s
            ORDER BY ts
        """, (hostid, mod))
        rows = [dict(row) for row in cur.fetchall()]

    return {
        "hostid": hostid,
        "mod": mod,
        "times": [str(r["time_label"]) for r in rows],
        "values": [r["value"] for r in rows],
    }
