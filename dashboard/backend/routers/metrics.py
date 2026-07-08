from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Query

from database import db_cursor
from sql_expr import C_DESC, C_MOD, C_TYPE, as_col

router = APIRouter(prefix="/api", tags=["metrics"])


@router.get("/metrics")
def get_metrics(type: Annotated[Optional[str], Query(alias="type")] = None):
    sql = (
        f"SELECT {C_MOD} {as_col('mod')}, {C_TYPE} {as_col('type')}, "
        f"{C_DESC} {as_col('desc')}, unit, tag FROM mod_detail"
    )
    params: list = []
    if type:
        sql += f" WHERE {C_TYPE} = %s"
        params.append(type)
    sql += f" ORDER BY {C_TYPE}, {C_MOD}"

    with db_cursor() as cur:
        cur.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]
