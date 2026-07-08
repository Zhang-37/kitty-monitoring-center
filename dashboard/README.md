# Kitty 服务器监控中心

基于 **FastAPI + Vue 3 + ECharts + MySQL** 的可交互服务器监控数据大屏，集成完整的数据分析流水线（ER 关系、时间戳解析、按小时/天汇总），支持桌面大屏与移动端简版。

---

## 效果预览

### 桌面大屏（2560×1440）

![Kitty 服务器监控中心大屏](docs/dashboard-preview.png)

| 区域 | 内容 |
|------|------|
| 左栏 | KPI 卡片、机房/指标/粒度/主机筛选、数据说明 |
| 中栏 | CPU 热力图、多主机趋势对比、单主机详情（CPU/内存/网络/负载） |
| 右栏 | 机房分布饼图、负责人统计、disk TOP10、告警列表 |
| 底部 | 20 台主机概览（CPU 值 + Sparkline 迷你趋势） |

**设计规格：** 2560×1440 设计稿 · 浅色企业风 · F11 全屏适合截图

### 手机扫码访问

桌面大屏右上角点击 **📱 扫码**，弹出公网二维码，手机用流量即可打开移动端（无需同一 WiFi）。

![手机扫码访问弹窗](docs/mobile-qr-preview.png)

| 功能 | 说明 |
|------|------|
| 公网隧道 | `start-tunnel.bat` 生成 `loca.lt` 地址并写入二维码 |
| 刷新二维码 | 隧道重启后点「刷新二维码」更新地址 |
| 预览移动端 | 在电脑浏览器新标签页打开 `/mobile` 页面 |

### 移动端简版（`/mobile`）

单页纵向滚动，无需 ECharts，加载更快，适合手机浏览器：

| 区块 | 内容 |
|------|------|
| KPI | 主机 / 指标 / 记录 / 告警 |
| 主机状态 | 20 台主机 CPU、内存、负载 |
| 机房分布 | CSS 条形图 |
| 告警列表 | CPU ≥80%、disk ≥85% |

屏宽 &lt; 768px 访问根路径时自动跳转 `/mobile`。

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 API | FastAPI、PyMySQL、python-dotenv |
| 数据库 | MySQL 8.0（Docker 容器 `kitty-mysql`） |
| 前端 | Vue 3、TypeScript、Vite、Vue Router、ECharts 5、Axios、qrcode |
| 公网隧道 | localtunnel（默认）、cloudflared HTTP2（可选） |
| 数据分析 | Python、Pandas、Matplotlib、SQLite |
| 数据源 | `src/data/*.dat` → `setup_mysql.py` 导入 MySQL |

---

## 项目结构

```
dashboard/
├── docs/
│   ├── dashboard-preview.png     ← 桌面大屏截图
│   └── mobile-qr-preview.png     ← 手机扫码弹窗截图
├── src/                          ← 数据分析模块
│   ├── data/                     ← 原始 .dat（79,275 行）
│   ├── 01_er_relations/          ← ER 关系 + 全量联查
│   ├── 02_timestamp_parse/       ← 时间戳解析 + 图表
│   ├── 03_hourly_aggregate/      ← 小时/天汇总 + 图表
│   ├── scripts/                  ← analyze.py / setup_db.py
│   └── README.md
├── backend/                      ← FastAPI + MySQL
│   ├── main.py
│   ├── setup_mysql.py
│   └── routers/
├── frontend/
│   ├── src/views/
│   │   ├── Dashboard.vue         ← 桌面大屏
│   │   └── DashboardMobile.vue   ← 移动端简版
│   ├── src/components/
│   │   └── MobileQrPanel.vue     ← 扫码弹窗
│   └── src/router/               ← 自动路由跳转
├── docker-compose.yml
├── start-all.bat                 ← ★ 一键启动
├── start-tunnel.bat              ← 公网隧道（手机扫码）
├── start-mysql.bat
├── init-db.bat
├── start.bat
├── stop-mysql.bat
├── kill-ports.bat
└── fix-docker-mirror.bat
```

---

## 快速开始

### 前置条件

- Docker Desktop（已启动）
- Python 3.10+
- Node.js 18+

### 一、启动监控大屏

```powershell
cd dashboard
.\start-all.bat
```

自动完成：Docker MySQL → 健康检查 → 首次从 `src/data/` 导入 → 启动前后端。

| 地址 | 说明 |
|------|------|
| http://localhost:5173 | 自动跳转（宽屏 → 桌面，窄屏 → 移动） |
| http://localhost:5173/desktop | 桌面大屏 |
| http://localhost:5173/mobile | 移动端简版 |
| http://localhost:8000/docs | Swagger API |
| http://localhost:8000/health | 健康检查 `{"status":"ok","hosts":20}` |

### 二、手机扫码访问（无需同一 WiFi）

```powershell
# 终端 1：保持运行
.\start-all.bat

# 终端 2：另开窗口
.\start-tunnel.bat
```

1. 等待出现 `Public URL ready! (localtunnel)` 和 `https://xxx.loca.lt/mobile`
2. 桌面大屏点击 **📱 扫码** → **刷新二维码**
3. 手机相机或微信扫一扫

**首次打开 localtunnel 链接：** 页面会要求输入显示的 **隧道 IP**（如 `123.112.11.5`），点 **Continue** 后即可进入移动端。同一手机约 7 天内只需确认一次。

> 隧道窗口必须保持开启；关闭后公网地址失效，需重新运行 `start-tunnel.bat` 并刷新二维码。

### 三、运行数据分析

```powershell
cd dashboard\src\scripts
.\run_all.bat
```

生成 CSV、PNG 与 `report.html`，打开各主题目录下的 `report.html` 查看报告。

### 第二次及以后

```powershell
.\start-all.bat
```

已有数据跳过导入；启动前自动释放 8000 / 5173 端口。

---

## 分步启动

```powershell
cd dashboard

.\start-mysql.bat    # 仅 MySQL
.\init-db.bat        # 导入 src/data
.\start.bat          # 仅前后端
.\start-tunnel.bat   # 公网隧道（需先 start-all）
.\stop-mysql.bat
.\kill-ports.bat
```

---

## 数据概览

| 表 | 行数 | 采集频率 | 说明 |
|----|------|----------|------|
| `host_detail` | 20 | — | 主机维度（机房、负责人、型号） |
| `mod_detail` | 55 | — | 指标字典（pref 20 + disk 35） |
| `pref_tsar` | 67,200 | 1 小时/次 | CPU、内存、网络、负载等 |
| `disk_tsar` | 12,000 | 5 分钟/次 | 磁盘 I/O 稀疏单点 |

- **pref 时间范围**：2026-07-01 ~ 2026-07-07
- **disk 时间范围**：2026-07-01 ~ 2026-08-11

---

## MySQL 配置

| 项 | 默认值 |
|----|--------|
| 容器名 | `kitty-mysql` |
| 主机 | `localhost` |
| 端口 | `3306` |
| 用户 | `root` |
| 密码 | `kitty123` |
| 数据库 | `kitty_monitoring` |

首次启动时 `.env.docker` 自动复制为 `backend/.env`。

---

## API 一览

| 接口 | 说明 |
|------|------|
| `GET /health` | 健康检查 |
| `GET /api/summary` | KPI 总览 |
| `GET /api/mobile-access` | 手机扫码公网地址 |
| `GET /api/hosts` | 20 台主机 + 最新 CPU/内存/负载 |
| `GET /api/hosts/locations` | 机房 / 负责人分布 |
| `GET /api/metrics?type=pref` | 指标字典 |
| `GET /api/pref/heatmap` | CPU 热力图 |
| `GET /api/pref/trend` | 多主机趋势 |
| `GET /api/pref/host/{id}` | 单主机多指标 |
| `GET /api/disk/top10` | disk TOP10 |
| `GET /api/disk/alerts` | disk 告警 |
| `GET /api/disk/cpu-alerts` | CPU 告警 |

---

## 桌面大屏交互

| 操作 | 效果 |
|------|------|
| **📱 扫码** | 弹出公网二维码 |
| 「轮播中」按钮 | 每 8 秒切换主机视角 |
| 热力图点击 | 联动选中主机 |
| 筛选器 | 机房 / 指标 / 粒度同步刷新 |
| 告警点击 | 跳转对应主机 |

**告警阈值：** CPU ≥ 80% · disk util ≥ 85%

---

## 数据流

```
src/data/*.dat
    ├─→ src/scripts/run_all.bat   → CSV / PNG / report.html
    └─→ backend/setup_mysql.py    → MySQL (kitty_monitoring)
              ↓
        FastAPI (/api/*)
              ↓
    ┌─────────┴─────────┐
    ↓                   ↓
/desktop (大屏)    /mobile (简版)
    ↑
start-tunnel.bat → 公网二维码
```

---

## 常见问题

### `start-tunnel.bat` 失败

| 现象 | 处理 |
|------|------|
| `Port 5173 not listening` | 先运行 `start-all.bat` |
| `Tunnel failed` | 关闭旧隧道窗口，重新运行；查看 `tunnel.log` |
| 无 `your url is` 输出 | 确认 Node.js 已安装，网络可访问 npm |

### 扫码后 Cloudflare Error 1033

cloudflared 隧道未真正连通。当前脚本**默认使用 localtunnel**，请确认二维码地址为 `loca.lt` 而非 `trycloudflare.com`。

### 扫码弹窗无二维码

1. 确认 `start-tunnel.bat` 已显示 `Public URL ready!`
2. 点弹窗内 **刷新二维码**
3. 重启 `Kitty-API` 窗口（加载 `/api/mobile-access` 接口）

### 手机页面空白

1. 电脑先访问 http://localhost:5173/mobile 确认有数据
2. `start-all.bat` 与隧道窗口均保持运行
3. localtunnel 首次需输入 IP 并点 Continue

### Docker 镜像拉取失败

```powershell
.\fix-docker-mirror.bat
# 重启 Docker Desktop
.\start-all.bat
```

### API 500 / 无数据

1. http://localhost:8000/health 应返回 `{"status":"ok","hosts":20}`
2. 关闭旧 Kitty-API 窗口，重新 `start-all.bat`
3. 浏览器 **Ctrl + Shift + R** 强刷

### 完全重置

```powershell
docker compose --env-file .env.docker down -v
.\start-all.bat
```

---

## 推荐阅读顺序

1. `start-all.bat` → 体验桌面大屏
2. `start-tunnel.bat` → 手机扫码访问
3. `src/scripts/run_all.bat` → 数据分析报告
4. `src/01_er_relations/er_diagram.md` → 表关系
5. http://localhost:8000/docs → API 设计

---

## 相关文档

- 数据分析：[`src/README.md`](src/README.md)
- 原始数据：[`src/data/README.md`](src/data/README.md)
- ER 关系图：[`src/01_er_relations/er_diagram.md`](src/01_er_relations/er_diagram.md)
