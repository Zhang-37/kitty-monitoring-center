# 原始数据

本目录存放 4 张监控表的原始 `.dat` 文件（制表符分隔，UTF-8 编码）。

## 文件清单

| 文件 | 表角色 | 行数约 | 说明 |
|------|--------|--------|------|
| `host_detail.dat` | 维度表 | 20 | 主机信息：hostid、hostname、负责人、型号、机房 |
| `mod_detail.dat` | 维度表 | 55 | 监控指标定义：mod、类型、描述、单位、标签 |
| `pref_tsar.dat` | 事实表 | 67200 | 系统性能时序（CPU/内存/网络等），**1 小时**采样 |
| `disk_tsar.dat` | 事实表 | 12000 | 磁盘 I/O 时序，**5 分钟**采样 |

## 字段结构

### host_detail.dat
```
hostid | hostname | owner | model | location1 | location2
```

### mod_detail.dat
```
mod | type | desc | unit | tag
```
- `type` 取值：`pref`（系统性能）或 `disk`（磁盘）

### pref_tsar.dat / disk_tsar.dat（结构相同）
```
ts | hostid | type | mod | value | tag
```
- `ts`：Unix 纪元**毫秒**时间戳（13 位整数）

## 表间关系速览

```
host_detail ──hostid──► pref_tsar / disk_tsar
mod_detail  ──mod────► pref_tsar / disk_tsar
```

详细 ER 图见 [`../01_er_relations/`](../01_er_relations/)

## 使用方式

- **Python 脚本**从 `data/` 直接读取：`scripts/analyze.py`
- **SQLite 导入**由 `scripts/setup_db.py` 自动加载到 `scripts/monitoring.db`

> 请勿手动修改列顺序或分隔符，脚本依赖制表符 `\t` 解析。
