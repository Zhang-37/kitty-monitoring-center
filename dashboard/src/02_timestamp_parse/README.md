# 02 · 时间戳解析（全量）

将 `data/` 中 **全部 67,200 + 12,000 条**时序记录的毫秒时间戳转换为人类可读时间。

## 快速入口

| 入口 | 说明 |
|------|------|
| **[`timestamp_converter.html`](timestamp_converter.html)** | **交互工具**：输入 ts 实时查看全部转换结果 |
| [`report.html`](report.html) | 全量数据报告：概览、图表、CSV 链接 |

## 全量输出文件

| 文件 | 行数 | 展现方式 | 说明 |
|------|------|----------|------|
| `pref_full_parsed.csv` | 67,200 | Excel / 报表 | 全部 pref 记录 + 解析时间字段 |
| `disk_full_parsed.csv` | 12,000 | Excel / 报表 | 全部 disk 记录 + 解析时间字段 |
| `timestamp_unique_pref.csv` | 168 | 对照表 | pref 所有唯一时间戳 |
| `timestamp_unique_disk.csv` | 12,000 | 对照表 | disk 所有唯一时间戳 |
| `data_overview.csv` | 2 | 统计表 | 起止时间、间隔、行数概览 |
| `sampling_interval.csv` | 2 | 统计表 | 两表采样频率 |
| `sql_pref_full_parsed.csv` | 67,200 | SQL 验证 | SQLite 版全量解析 |
| `sql_disk_full_parsed.csv` | 12,000 | SQL 验证 | SQLite 版全量解析 |

## 图表

| 文件 | 说明 |
|------|------|
| `chart_daily_volume.png` | pref / disk 每日记录数柱状图 |
| `chart_interval_dist.png` | disk 相邻时间戳间隔分布（分钟） |

## 新增解析字段

每条记录在原始字段基础上增加：

| 字段 | 示例 |
|------|------|
| `utc_time` | `2026-06-30 16:00:00+00:00` |
| `local_time` | `2026-07-01 00:00:00+08:00` |
| `local_datetime` | `2026-07-01 00:00:00` |
| `local_date` | `2026-07-01` |
| `local_hour` | `00:00` |

## 转换公式

```python
pd.to_datetime(ts, unit="ms").dt.tz_localize("UTC").dt.tz_convert("Asia/Shanghai")
```

```sql
datetime(ts / 1000, 'unixepoch', 'localtime')
```

## 推荐阅读顺序

1. 打开 `report.html` → 总览
2. Excel 打开 `pref_full_parsed.csv` → 全量逐行验证
3. 查看 `chart_daily_volume.png` → 理解数据时间跨度
4. 查看 `chart_interval_dist.png` → 理解 disk 稀疏采样特征
5. 对照 `sql_pref_full_parsed.csv` → 学习 SQL 写法

## 重新生成

```powershell
cd scripts
python setup_db.py   # SQL 版 CSV
python analyze.py    # Python 版 CSV + 图表 + report.html
```
