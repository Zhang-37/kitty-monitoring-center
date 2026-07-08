# ER 关系图（完整版）

## 图片版（推荐）

![监控数据库 ER 关系图](er_diagram.png)

> 维度表在上、事实表在下；连线标注采样频率与关联键。

---

## Mermaid 版（可编辑预览）

```mermaid
erDiagram
    HOST_DETAIL ||--o{ DISK_TSAR : "hostid · 5分钟/次"
    HOST_DETAIL ||--o{ PREF_TSAR : "hostid · 1小时/次"
    MOD_DETAIL  ||--o{ DISK_TSAR : "mod + type=disk"
    MOD_DETAIL  ||--o{ PREF_TSAR : "mod + type=pref"

    HOST_DETAIL {
        varchar_32  hostid     PK "主机ID"
        varchar_128 hostname      "主机名"
        varchar_64  owner         "负责人"
        varchar_64  model         "硬件型号"
        varchar_32  location1     "机房"
        varchar_32  location2     "机柜"
    }

    MOD_DETAIL {
        varchar_64  mod      PK "指标代码"
        varchar_16  type         "pref或disk"
        varchar_128 desc         "指标描述"
        varchar_32  unit         "计量单位"
        varchar_64  tag          "分类标签"
    }

    DISK_TSAR {
        bigint      ts           "毫秒时间戳"
        varchar_32  hostid   FK  "→ HOST_DETAIL"
        varchar_16  type         "固定值 disk"
        varchar_64  mod      FK  "→ MOD_DETAIL"
        varchar_64  value        "指标采样值"
        varchar_64  tag          "冗余标签"
    }

    PREF_TSAR {
        bigint      ts           "毫秒时间戳"
        varchar_32  hostid   FK  "→ HOST_DETAIL"
        varchar_16  type         "固定值 pref"
        varchar_64  mod      FK  "→ MOD_DETAIL"
        varchar_64  value        "指标采样值"
        varchar_64  tag          "冗余标签"
    }
```

---

## 表角色与数据规模

| 表名 | 角色 | 行数 | 说明 |
|------|------|------|------|
| `HOST_DETAIL` | 维度表 | 20 | 服务器资产台账，主键 `hostid` |
| `MOD_DETAIL` | 维度表 | 55 | 监控指标字典（pref 20 + disk 35） |
| `PREF_TSAR` | 事实表 | 67,200 | 系统性能时序，**1 小时/次**批量采集 |
| `DISK_TSAR` | 事实表 | 12,000 | 磁盘 I/O 时序，**5 分钟/次**稀疏单点 |

---

## 字段字典

### HOST_DETAIL（主机维度表）

| 字段 | 类型 | 键 | 说明 | 示例 |
|------|------|----|------|------|
| hostid | varchar(32) | PK | 主机唯一标识 | `host001` |
| hostname | varchar(128) | | 主机域名 | `server-001.hismartlab.cn` |
| owner | varchar(64) | | 负责人 | `陈三` |
| model | varchar(64) | | 硬件型号 | `Dell R750` |
| location1 | varchar(32) | | 机房 | `A机房` |
| location2 | varchar(32) | | 机柜 | `机柜12` |

### MOD_DETAIL（指标维度表）

| 字段 | 类型 | 键 | 说明 | 示例 |
|------|------|----|------|------|
| mod | varchar(64) | PK | 指标代码 | `cpu_usage` |
| type | varchar(16) | | 指标类别 | `pref` / `disk` |
| desc | varchar(128) | | 中文描述 | `CPU综合使用率` |
| unit | varchar(32) | | 计量单位 | `%` |
| tag | varchar(64) | | 分类标签 | `cpu_percent` |

### PREF_TSAR（系统性能事实表）

| 字段 | 类型 | 键 | 说明 | 示例 |
|------|------|----|------|------|
| ts | bigint | | Unix 纪元**毫秒**时间戳 | `1782835200000` |
| hostid | varchar(32) | FK | 关联主机 | `host001` |
| type | varchar(16) | | 固定值 | `pref` |
| mod | varchar(64) | FK | 关联指标 | `cpu_usage` |
| value | varchar(64) | | 采样值（数值型） | `43.87` |
| tag | varchar(64) | | 冗余标签（便于查询） | `cpu_percent` |

### DISK_TSAR（磁盘 I/O 事实表）

| 字段 | 类型 | 键 | 说明 | 示例 |
|------|------|----|------|------|
| ts | bigint | | Unix 纪元**毫秒**时间戳 | `1782835200000` |
| hostid | varchar(32) | FK | 关联主机 | `host003` |
| type | varchar(16) | | 固定值 | `disk` |
| mod | varchar(64) | FK | 关联指标 | `sda_util` |
| value | varchar(64) | | 采样值（数值型） | `88.47` |
| tag | varchar(64) | | 冗余标签 | `disk_util_percent` |

---

## 关联关系详解

| 关系 | 基数 | 关联键 | 采样频率 | 含义 |
|------|------|--------|----------|------|
| HOST_DETAIL → PREF_TSAR | 1 : N | `hostid` | **1 小时/次** | 一台主机有多条性能时序 |
| HOST_DETAIL → DISK_TSAR | 1 : N | `hostid` | **5 分钟/次** | 一台主机有多条磁盘时序 |
| MOD_DETAIL → PREF_TSAR | 1 : N | `mod` + `type='pref'` | — | 一个 pref 指标有多条采样 |
| MOD_DETAIL → DISK_TSAR | 1 : N | `mod` + `type='disk'` | — | 一个 disk 指标有多条采样 |

> **注意**：`PREF_TSAR` 与 `DISK_TSAR` 结构相同但按 `type` 分表，彼此无直接外键。

---

## 数据流向

```mermaid
flowchart TB
    subgraph 维度层
        H[HOST_DETAIL<br/>20台主机]
        M[MOD_DETAIL<br/>55个指标]
    end

    subgraph 事实层
        P[PREF_TSAR<br/>67200行 · 1h/次]
        D[DISK_TSAR<br/>12000行 · 5min/次]
    end

    H -->|"hostid"| P
    H -->|"hostid"| D
    M -->|"mod+type=pref"| P
    M -->|"mod+type=disk"| D

    P --> A1[时间戳解析<br/>ts → 年月日时分]
    D --> A1
    P --> A2[按小时汇总<br/>AVG / MAX / COUNT]
    D --> A2
```

---

## 典型联查路径

```sql
-- 查某台主机某指标的时序（含中文描述）
SELECT h.hostname, m.desc, m.unit,
       p.ts, p.value,
       datetime(p.ts/1000, 'unixepoch', 'localtime') AS local_time
FROM pref_tsar p
JOIN host_detail h ON p.hostid = h.hostid
JOIN mod_detail  m ON p.mod = m.mod AND p.type = m.type
WHERE h.hostid = 'host001' AND m.mod = 'cpu_usage'
ORDER BY p.ts;
```
