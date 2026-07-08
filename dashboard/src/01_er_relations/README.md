# 01 · ER 关系分析（全量）

## 快速入口

| 资源 | 说明 |
|------|------|
| [`er_diagram.png`](er_diagram.png) | **完整 ER 图**（字段类型、PK/FK、采样频率标注） |
| [`er_diagram.md`](er_diagram.md) | 可编辑 Mermaid + 字段字典 + 数据流向图 |
| [`report.html`](report.html) | HTML 报告（表格预览 + 文件链接） |
| [`relations.txt`](relations.txt) | 文字版关联规则与采样说明 |

## 四表关系一览

```
                    ┌─────────────┐
                    │ HOST_DETAIL │  维度表 · 20台主机
                    └──────┬──────┘
                           │ hostid (1:N)
              ┌────────────┼────────────┐
              ▼                         ▼
     ┌────────────────┐       ┌────────────────┐
     │   PREF_TSAR    │       │   DISK_TSAR    │
     │ 67200行·1h/次  │       │ 12000行·5min/次│
     └───────┬────────┘       └───────┬────────┘
             │ mod+type               │ mod+type
             └──────────┬─────────────┘
                        ▼
                 ┌─────────────┐
                 │ MOD_DETAIL  │  维度表 · 55个指标
                 └─────────────┘
```

## 全量输出文件

| 文件 | 行数约 | 说明 |
|------|--------|------|
| `join_pref_full.csv` | 400 | 20主机 × 20 pref 指标联查统计 |
| `join_disk_full.csv` | 700 | 20主机 × 35 disk 指标联查统计 |
| `sql_join_pref_full.csv` | 400 | SQL 版 pref 联查 |
| `sql_join_disk_full.csv` | 700 | SQL 版 disk 联查 |
| `table_stats.csv` | 4 | 四表规模统计 |

## 推荐阅读顺序

1. 查看 `er_diagram.png` → 完整关系、字段、采样频率
2. 打开 `er_diagram.md` → 字段字典、数据流向、联查 SQL 示例
3. 阅读 `relations.txt` → 关联规则文字版
4. Excel 打开 `join_pref_full.csv` → 验证真实联查数据
5. 打开 `report.html` → 汇总预览

## 重新生成

```powershell
cd scripts
python setup_db.py
python analyze.py
```

> `er_diagram.png` 和 `er_diagram.md` 为手工维护的 enriched 版本，不随脚本覆盖。
