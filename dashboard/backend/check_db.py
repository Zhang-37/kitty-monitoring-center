"""检查 MySQL 是否已导入数据。退出码 0=已就绪，1=需要初始化。"""
from __future__ import annotations

import sys

try:
    from database import db_cursor

    with db_cursor() as cur:
        cur.execute("SELECT COUNT(*) AS cnt FROM host_detail")
        if cur.fetchone()["cnt"] >= 20:
            sys.exit(0)
    sys.exit(1)
except Exception:
    sys.exit(1)
