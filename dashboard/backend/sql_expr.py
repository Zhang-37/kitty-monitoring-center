"""MySQL 时间表达式与保留字列名（毫秒时间戳）。"""

HOUR_LABEL = "FROM_UNIXTIME(FLOOR(ts / 3600000) * 3600000 / 1000)"
TS_LABEL = "FROM_UNIXTIME(ts / 1000)"
DAY_LABEL_FROM_HOUR = "FROM_UNIXTIME(FLOOR(hour_ts / 86400000) * 86400000 / 1000)"


def col(name: str, table: str | None = None) -> str:
    """生成带反引号的列引用，如 p.`mod`"""
    return f"{table}.`{name}`" if table else f"`{name}`"


def as_col(name: str) -> str:
    """生成保留字安全别名，如 AS `mod`"""
    return f"AS `{name}`"


C_MOD = col("mod")
C_TYPE = col("type")
C_VALUE = col("value")
C_DESC = col("desc")
MOD_DESC = C_DESC

P_MOD = col("mod", "p")
P_VALUE = col("value", "p")
D_MOD = col("mod", "d")
D_VALUE = col("value", "d")
M_MOD = col("mod", "m")
M_TYPE = col("type", "m")
M_DESC = col("desc", "m")
H_MOD = col("mod", "hourly")
