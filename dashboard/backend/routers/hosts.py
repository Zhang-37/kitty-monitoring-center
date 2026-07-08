from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Query

from database import db_cursor
from sql_expr import C_MOD, C_VALUE, as_col

router = APIRouter(prefix="/api", tags=["hosts"])


@router.get("/hosts")
def get_hosts(location: Annotated[Optional[str], Query()] = None):
    sql = """
        SELECT hostid, hostname, `owner`, model, location1, location2
        FROM host_detail
    """
    params: list = []
    if location:
        sql += " WHERE location1 = %s"
        params.append(location)
    sql += " ORDER BY hostid"

    with db_cursor() as cur:
        cur.execute(sql, params)
        hosts = [dict(row) for row in cur.fetchall()]

        for host in hosts:
            cur.execute(f"""
                SELECT {C_VALUE} {as_col('value')} FROM pref_tsar
                WHERE hostid = %s AND {C_MOD} = 'cpu_usage'
                ORDER BY ts DESC LIMIT 1
            """, (host["hostid"],))
            row = cur.fetchone()
            host["latest_cpu"] = round(row["value"], 2) if row else None

            cur.execute(f"""
                SELECT {C_VALUE} {as_col('value')} FROM pref_tsar
                WHERE hostid = %s AND {C_MOD} = 'mem_used'
                ORDER BY ts DESC LIMIT 1
            """, (host["hostid"],))
            row = cur.fetchone()
            host["latest_mem"] = round(row["value"], 2) if row else None

            cur.execute(f"""
                SELECT {C_VALUE} {as_col('value')} FROM pref_tsar
                WHERE hostid = %s AND {C_MOD} = 'load1'
                ORDER BY ts DESC LIMIT 1
            """, (host["hostid"],))
            row = cur.fetchone()
            host["latest_load"] = round(row["value"], 2) if row else None

    return hosts


@router.get("/hosts/locations")
def get_locations():
    with db_cursor() as cur:
        cur.execute("""
            SELECT location1, COUNT(*) AS host_count
            FROM host_detail
            GROUP BY location1
            ORDER BY host_count DESC
        """)
        locations = [dict(row) for row in cur.fetchall()]

        cur.execute("""
            SELECT `owner`, COUNT(*) AS host_count
            FROM host_detail
            GROUP BY `owner`
            ORDER BY host_count DESC
        """)
        owners = [dict(row) for row in cur.fetchall()]

    return {"locations": locations, "owners": owners}
