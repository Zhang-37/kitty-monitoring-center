# 服务器监控数据分析

四张监控表 ER 关系、时间戳解析、按小时汇总 —— **全量**学习项目。  
本目录为 [`dashboard`](../) 项目的数据分析模块，与大屏共用 `data/` 原始数据。

## 快速开始

```powershell
cd dashboard\src\scripts
.\run_all.bat
```

生成后，**优先打开各目录下的 `report.html`** 查看可视化报告。

## 目录结构

```
dashboard/
├── src/                         ← 本目录（数据分析）
│   ├── data/                    ← 原始 .dat（4 文件，共 79,275 行）
│   ├── 01_er_relations/         ← ER 关系（全量联查 + report.html）
│   ├── 02_timestamp_parse/      ← 时间戳解析（79,200 行全量解析 + 图表）
│   ├── 03_hourly_aggregate/     ← 小时汇总（67,200+11,896 行 + 5 张图）
│   └── scripts/                 ← 运行脚本 + monitoring.db
├── backend/                     ← FastAPI + MySQL
├── frontend/                    ← Vue 3 大屏
└── start-all.bat                ← 一键启动大屏
```

## 三个主题 · 全量规模

| 主题 | 核心全量文件 | 规模 |
|------|-------------|------|
| ER 关系 | `join_pref_full.csv` | 400 组主机×指标 |
| 时间戳 | `pref_full_parsed.csv` + `disk_full_parsed.csv` | **79,200 行** |
| 小时汇总 | `hourly_pref_all.csv` + `hourly_disk_all.csv` | **79,096 行** |
| 天汇总 | `daily_pref_all.csv`（仅 pref，基于小时） | **~2,800 行** |

## 展现方式一览

| 类型 | 用途 | 位置 |
|------|------|------|
| **监控大屏** | 可交互总览、筛选、轮播、告警 | [`../`](../)（dashboard 根目录） |
| **report.html** | 一页总览：表格预览 + 图表 + 文件链接 | 每个主题目录 |
| **CSV 全量表** | Excel 打开，筛选分析 | 各主题目录 |
| **PNG 图表** | 热力图、趋势图、分布图 | `02_` / `03_` 目录 |
| **sql_*.csv** | SQL 写法验证对照 | 各主题目录 |
| **summary.txt** | 纯文本规则说明 | 各主题目录 |

## 监控大屏

数据分析完成后，可启动同项目下的交互式大屏查看同源数据：

```powershell
cd dashboard
.\start-all.bat
```

预览效果见 [`../docs/dashboard-preview.png`](../docs/dashboard-preview.png)。

## 数据说明

- `pref_tsar`：67,200 行，168 小时 × 20 主机 × 20 指标（规整）
- `disk_tsar`：12,000 行，稀疏单点（每条仅 1 主机+1 指标+1 时刻）

详细字段见 [`data/README.md`](data/README.md)。
