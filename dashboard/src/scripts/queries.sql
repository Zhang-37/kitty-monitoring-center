-- ============================================================
-- 监控数据库 SQL 查询示例
-- 数据库文件: monitoring.db （由 setup_db.py 生成）
-- ============================================================

-- ------------------------------------------------------------
-- 1. ER 关系验证：主机 + 指标 + 时序 三表联查
-- ------------------------------------------------------------
SELECT
    h.hostid,
    h.hostname,
    h.owner,
    m.mod,
    m.desc,
    m.unit,
    p.ts,
    datetime(p.ts / 1000, 'unixepoch', 'localtime') AS ts_readable,
    p.value
FROM pref_tsar p
JOIN host_detail h ON p.hostid = h.hostid
JOIN mod_detail  m ON p.mod = m.mod AND p.type = m.type
WHERE h.hostid = 'host001' AND m.mod = 'cpu_usage'
ORDER BY p.ts
LIMIT 10;

-- ------------------------------------------------------------
-- 2. 时间戳解析：毫秒 → 可读时间
-- ------------------------------------------------------------
SELECT
    ts,
    ts / 1000 AS ts_seconds,
    datetime(ts / 1000, 'unixepoch') AS utc_time,
    datetime(ts / 1000, 'unixepoch', 'localtime') AS local_time,
    strftime('%Y-%m-%d %H:%M:%S', ts / 1000, 'unixepoch', 'localtime') AS formatted
FROM pref_tsar
LIMIT 5;

-- ------------------------------------------------------------
-- 3. 按小时汇总：平均值、最大值、采样数
--    hour_ts = 截断到整点小时的毫秒时间戳
-- ------------------------------------------------------------

-- 3a. disk_tsar（5 分钟采样，每小时约 12 个点）
SELECT
    (ts / 3600000) * 3600000 AS hour_ts,
    datetime((ts / 3600000) * 3600000 / 1000, 'unixepoch', 'localtime') AS hour_label,
    hostid,
    mod,
    ROUND(AVG(value), 2)  AS avg_value,
    ROUND(MAX(value), 2)  AS max_value,
    COUNT(*)              AS sample_cnt
FROM disk_tsar
WHERE hostid = 'host001' AND mod = 'sda_util'
GROUP BY hour_ts, hostid, mod
ORDER BY hour_ts;

-- 3b. pref_tsar（1 小时采样，每小时 1 个点）
SELECT
    (ts / 3600000) * 3600000 AS hour_ts,
    datetime((ts / 3600000) * 3600000 / 1000, 'unixepoch', 'localtime') AS hour_label,
    hostid,
    mod,
    ROUND(AVG(value), 2)  AS avg_value,
    ROUND(MAX(value), 2)  AS max_value,
    COUNT(*)              AS sample_cnt
FROM pref_tsar
WHERE hostid = 'host001' AND mod = 'cpu_usage'
GROUP BY hour_ts, hostid, mod
ORDER BY hour_ts;

-- 3c. 带维度信息的小时汇总（全主机 CPU 使用率）
SELECT
    datetime((p.ts / 3600000) * 3600000 / 1000, 'unixepoch', 'localtime') AS hour_label,
    h.hostname,
    h.owner,
    m.desc,
    m.unit,
    ROUND(AVG(p.value), 2) AS avg_value,
    ROUND(MAX(p.value), 2) AS max_value,
    COUNT(*)               AS sample_cnt
FROM pref_tsar p
JOIN host_detail h ON p.hostid = h.hostid
JOIN mod_detail  m ON p.mod = m.mod AND p.type = m.type
WHERE m.mod = 'cpu_usage'
GROUP BY (p.ts / 3600000) * 3600000, h.hostid, m.mod
ORDER BY hour_label, h.hostname
LIMIT 20;

-- ------------------------------------------------------------
-- 4. 按天汇总（仅最小粒度为小时的 pref_tsar）
--    先按小时汇总，再基于 hour_ts 按天二次聚合
-- ------------------------------------------------------------
WITH hourly AS (
    SELECT (ts / 3600000) * 3600000 AS hour_ts,
           hostid, type, mod,
           AVG(value)  AS avg_value,
           MAX(value)  AS max_value,
           MIN(value)  AS min_value,
           COUNT(*)    AS sample_cnt
    FROM pref_tsar
    GROUP BY hour_ts, hostid, mod
)
SELECT
    datetime(((hour_ts / 86400000) * 86400000) / 1000, 'unixepoch', 'localtime') AS day_label,
    hostid, mod,
    ROUND(AVG(avg_value), 2)  AS avg_value,
    ROUND(MAX(max_value), 2)  AS max_value,
    ROUND(MIN(min_value), 2)  AS min_value,
    SUM(sample_cnt)           AS sample_cnt,
    COUNT(*)                  AS hour_cnt
FROM hourly
WHERE hostid = 'host001' AND mod = 'cpu_usage'
GROUP BY (hour_ts / 86400000) * 86400000, hostid, mod
ORDER BY day_label;
