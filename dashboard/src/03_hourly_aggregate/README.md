# 03 · 按小时 / 按天 汇总（全量）

对 `data/` 中时序数据先按**小时**分桶汇总；若最小粒度为**小时**（pref_tsar），再基于小时结果汇总为**天**。

## 快速入口

**推荐先打开 [`report.html`](report.html)** — 含小时热力图、按天趋势图等可视化总览。

## 汇总逻辑

```
pref_tsar（最小粒度=1小时）
  原始数据 → 按小时汇总 → hourly_pref_all.csv
           → 按天汇总   → daily_pref_all.csv  ✅

disk_tsar（最小粒度=5分钟，稀疏单点）
  原始数据 → 按小时汇总 → hourly_disk_all.csv
           → 不汇总为天  ❌
```

| 表 | 最小粒度 | 小时汇总 | 天汇总 |
|----|----------|----------|--------|
| pref_tsar | 1 小时 | ✅ | ✅（基于小时） |
| disk_tsar | 5 分钟 | ✅ | ❌ |

## 全量输出文件

### 小时汇总

| 文件 | 行数约 | 说明 |
|------|--------|------|
| `hourly_pref_all.csv` | 67,200 | pref 全量小时汇总 |
| `hourly_disk_all.csv` | 11,896 | disk 全量小时汇总 |
| `hourly_overview.csv` | 2 | 小时汇总规模对比 |
| `sql_hourly_pref_all.csv` | 67,200 | SQL 版 |
| `sql_hourly_disk_all.csv` | 11,896 | SQL 版 |

### 按天汇总（仅 pref）

| 文件 | 行数约 | 说明 |
|------|--------|------|
| `daily_pref_all.csv` | ~2,800 | pref 小时→天 全量汇总 |
| `daily_overview.csv` | 1 | 按天汇总规模统计 |
| `granularity_detect.csv` | 2 | 两表最小粒度检测 |
| `sql_daily_pref_all.csv` | ~2,800 | SQL 版（CTE 先小时后天） |

## 字段含义

### 小时汇总

| 字段 | 含义 |
|------|------|
| `hour_ts` / `hour_label` | 整点小时 |
| `avg_value` | 小时内均值 |
| `max_value` | 小时内峰值 |
| `sample_cnt` | 小时内采样点数 |

### 按天汇总（基于小时）

| 字段 | 含义 |
|------|------|
| `day_ts` / `day_label` | 自然日（如 `2026-07-01`） |
| `avg_value` | **日均值**（当天各小时均值的平均） |
| `max_value` | **日峰值**（当天各小时峰值的最大值） |
| `min_value` | **日最低**（当天各小时最低的最小值） |
| `sample_cnt` | 当天小时采样数**之和**（pref 正常≈24） |
| `hour_cnt` | 当天有数据的小时数 |

## 图表

| 文件 | 说明 |
|------|------|
| `chart_cpu_heatmap.png` | 20 主机 CPU **小时**热力图 |
| `chart_all_hosts_cpu.png` | 20 主机 CPU **小时**趋势 |
| `chart_cpu_daily.png` | 20 主机 CPU **日均**趋势 |
| `chart_host001_cpu_daily.png` | host001 CPU 按天柱+峰值线 |
| `chart_host001_metrics.png` | host001 核心指标小时趋势 |
| `chart_disk_sample_cnt.png` | disk 小时 sample_cnt 分布 |

## 分桶公式

```
hour_ts = (ts // 3_600_000) * 3_600_000
day_ts  = (hour_ts // 86_400_000) * 86_400_000   # 仅小时粒度表
```

## 推荐阅读顺序

1. 打开 `report.html` → 查看粒度检测 + 按天图表
2. 打开 `granularity_detect.csv` → 确认哪张表可汇总为天
3. Excel 打开 `daily_pref_all.csv` → 按天分析
4. 对照 `hourly_pref_all.csv` → 理解小时→天的聚合关系
5. 查看 `sql_daily_pref_all.csv` → 学习 CTE 两步汇总 SQL

## 重新生成

```powershell
cd scripts
python setup_db.py
python analyze.py
```
