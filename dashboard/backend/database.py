from __future__ import annotations

from contextlib import contextmanager
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from config import load_config


def get_connection(database: str | None = None) -> pymysql.connections.Connection:
    cfg = load_config()
    return pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=database or cfg.database,
        charset=cfg.charset,
        cursorclass=DictCursor,
        autocommit=False,
    )


@contextmanager
def db_cursor():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def row_to_dict(row: Any) -> dict:
    if row is None:
        return {}
    return dict(row)
