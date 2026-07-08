# Data_base · Kitty 服务器监控中心

基于 **20 台主机、55 项监控指标、79,200 条时序记录** 的全量学习项目，包含数据分析流水线与可交互监控大屏，统一收纳在 `dashboard/` 目录。

---

## 项目预览

### 桌面大屏

![Kitty 服务器监控中心](dashboard/docs/dashboard-preview.png)

### 手机扫码访问

![手机扫码访问](dashboard/docs/mobile-qr-preview.png)

---

## 快速开始

```powershell
cd dashboard
.\start-all.bat
```

| 地址 | 说明 |
|------|------|
| http://localhost:5173/desktop | 桌面大屏 |
| http://localhost:5173/mobile | 移动端简版 |

手机跨网访问：另开终端运行 `.\start-tunnel.bat`，大屏点 **📱 扫码**。

---

## 项目说明

全部内容位于 [`dashboard/`](dashboard/)，详见 [`dashboard/README.md`](dashboard/README.md)。

| 模块 | 路径 | 说明 |
|------|------|------|
| 原始数据 | `dashboard/src/data/` | 4 张监控表 `.dat` |
| 数据分析 | `dashboard/src/01_er_relations/` 等 | ER、时间戳、小时汇总 |
| 分析脚本 | `dashboard/src/scripts/` | Python + SQLite |
| 监控大屏 | `dashboard/frontend/` | Vue 3 桌面 + 移动简版 |
| 后端 API | `dashboard/backend/` | FastAPI + MySQL |
| 公网隧道 | `dashboard/start-tunnel.bat` | 手机扫码跨网访问 |

---

## 许可证

学习项目，仅供个人学习与作品集展示使用。
