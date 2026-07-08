"""
Python 全量分析脚本。
使用 data/ 下全部原始数据，输出完整 CSV、统计表、图表与 HTML 报告。
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
ER_DIR = ROOT_DIR / "01_er_relations"
TS_DIR = ROOT_DIR / "02_timestamp_parse"
HOURLY_DIR = ROOT_DIR / "03_hourly_aggregate"
HOUR_MS = 3_600_000
DAY_MS = 86_400_000
TZ = "Asia/Shanghai"


def load_data() -> dict[str, pd.DataFrame]:
    return {
        "host": pd.read_csv(DATA_DIR / "host_detail.dat", sep="\t"),
        "mod": pd.read_csv(DATA_DIR / "mod_detail.dat", sep="\t"),
        "pref": pd.read_csv(DATA_DIR / "pref_tsar.dat", sep="\t"),
        "disk": pd.read_csv(DATA_DIR / "disk_tsar.dat", sep="\t"),
    }


def to_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def add_parsed_time(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    dt_utc = pd.to_datetime(out["ts"], unit="ms", utc=True)
    out["utc_time"] = dt_utc
    out["local_time"] = dt_utc.dt.tz_convert(TZ)
    out["local_date"] = out["local_time"].dt.strftime("%Y-%m-%d")
    out["local_hour"] = out["local_time"].dt.strftime("%H:%M")
    out["local_datetime"] = out["local_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    return out


def hourly_bucket(ts: pd.Series) -> pd.Series:
    return (ts // HOUR_MS) * HOUR_MS


def aggregate_hourly(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["hour_ts"] = hourly_bucket(work["ts"])
    agg = (
        work.groupby(["hour_ts", "hostid", "type", "mod"], as_index=False)
        .agg(
            avg_value=("value", "mean"),
            max_value=("value", "max"),
            min_value=("value", "min"),
            sample_cnt=("value", "count"),
        )
    )
    agg["hour_label"] = (
        pd.to_datetime(agg["hour_ts"], unit="ms", utc=True)
        .dt.tz_convert(TZ)
        .dt.strftime("%Y-%m-%d %H:%M:%S")
    )
    return agg


def detect_min_granularity(df: pd.DataFrame, table_name: str) -> dict:
    """检测表的最小时间粒度（最常见相邻时间戳间隔）。"""
    ts_sorted = df["ts"].drop_duplicates().sort_values()
    diffs = ts_sorted.diff().dropna()
    interval_ms = int(diffs.mode().iloc[0]) if len(diffs) else 0
    if interval_ms >= DAY_MS:
        label = "天"
    elif interval_ms >= HOUR_MS:
        label = "小时"
    else:
        label = "分钟"
    return {
        "表": table_name,
        "最小粒度(ms)": interval_ms,
        "最小粒度": label,
        "是否小时粒度": interval_ms == HOUR_MS,
        "可汇总为天": interval_ms == HOUR_MS,
    }


def aggregate_daily_from_hourly(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """将小时粒度汇总结果进一步按天聚合。"""
    work = hourly_df.copy()
    work["day_ts"] = (work["hour_ts"] // DAY_MS) * DAY_MS

    dim_cols = [c for c in ["hostname", "owner", "desc", "unit"] if c in work.columns]
    group_keys = ["day_ts", "hostid", "type", "mod"] + dim_cols

    agg = (
        work.groupby(group_keys, as_index=False, dropna=False)
        .agg(
            avg_value=("avg_value", "mean"),
            max_value=("max_value", "max"),
            min_value=("min_value", "min"),
            sample_cnt=("sample_cnt", "sum"),
            hour_cnt=("hour_ts", "nunique"),
        )
    )
    agg["day_label"] = (
        pd.to_datetime(agg["day_ts"], unit="ms", utc=True)
        .dt.tz_convert(TZ)
        .dt.strftime("%Y-%m-%d")
    )
    return agg


def write_html(path: Path, title: str, sections: list[tuple[str, str]]) -> None:
    body = "\n".join(
        f"<section><h2>{h}</h2>{content}</section>" for h, content in sections
    )
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="UTF-8"><title>{title}</title>
<style>
body {{ font-family: "Microsoft YaHei", sans-serif; margin: 24px; color: #222; }}
h1 {{ border-bottom: 2px solid #2196F3; padding-bottom: 8px; }}
section {{ margin: 24px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
th, td {{ border: 1px solid #ddd; padding: 6px 10px; text-align: left; }}
th {{ background: #f5f5f5; }}
img {{ max-width: 100%; margin: 12px 0; border: 1px solid #eee; }}
a {{ color: #1976D2; }}
.note {{ background: #fff8e1; padding: 12px; border-left: 4px solid #ffc107; }}
</style></head><body>
<h1>{title}</h1>
{body}
<p style="color:#888;font-size:12px;">生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
</body></html>"""
    path.write_text(html, encoding="utf-8")


def df_to_html_table(df: pd.DataFrame, max_rows: int = 15) -> str:
    return df.head(max_rows).to_html(index=False, border=0, classes="")


# ── ER ──────────────────────────────────────────────────────────────

def analyze_er(data: dict[str, pd.DataFrame]) -> None:
    host, mod, pref, disk = data["host"], data["mod"], data["pref"], data["disk"]
    ER_DIR.mkdir(parents=True, exist_ok=True)

    er_stats = pd.DataFrame([
        {"表名": "host_detail", "行数": len(host), "主键": "hostid", "角色": "维度表-主机", "采集频率": "—"},
        {"表名": "mod_detail",  "行数": len(mod),  "主键": "mod",    "角色": "维度表-指标", "采集频率": "—"},
        {"表名": "pref_tsar",   "行数": len(pref), "主键": "ts+hostid+mod", "角色": "事实表-系统性能", "采集频率": "1小时/次"},
        {"表名": "disk_tsar",   "行数": len(disk), "主键": "ts+hostid+mod", "角色": "事实表-磁盘IO", "采集频率": "5分钟/次"},
    ])
    to_csv(er_stats, ER_DIR / "table_stats.csv")

    joined_pref = (
        pref.merge(host, on="hostid")
        .merge(mod, on=["mod", "type"])
        .groupby(["hostid", "hostname", "owner", "location1", "mod", "desc", "unit"], as_index=False, dropna=False)
        .agg(sample_count=("ts", "count"), first_ts=("ts", "min"), last_ts=("ts", "max"))
    )
    joined_disk = (
        disk.merge(host, on="hostid")
        .merge(mod, on=["mod", "type"])
        .groupby(["hostid", "hostname", "owner", "location1", "mod", "desc", "unit"], as_index=False, dropna=False)
        .agg(sample_count=("ts", "count"), first_ts=("ts", "min"), last_ts=("ts", "max"))
    )
    to_csv(joined_pref, ER_DIR / "join_pref_full.csv")
    to_csv(joined_disk, ER_DIR / "join_disk_full.csv")

    relations_path = ER_DIR / "relations.txt"
    if not relations_path.exists():
        relations = f"""# ER 关系说明（全量）

## 表概览
{er_stats.to_string(index=False)}

## 全量联查统计
- pref 主机×指标组合: {len(joined_pref)} 组
- disk 主机×指标组合: {len(joined_disk)} 组
"""
        relations_path.write_text(relations, encoding="utf-8")

    rel_table = pd.DataFrame([
        {"关系": "HOST_DETAIL → PREF_TSAR", "基数": "1:N", "关联键": "hostid", "采样": "1小时/次"},
        {"关系": "HOST_DETAIL → DISK_TSAR", "基数": "1:N", "关联键": "hostid", "采样": "5分钟/次"},
        {"关系": "MOD_DETAIL → PREF_TSAR",  "基数": "1:N", "关联键": "mod + type=pref", "采样": "—"},
        {"关系": "MOD_DETAIL → DISK_TSAR",  "基数": "1:N", "关联键": "mod + type=disk", "采样": "—"},
    ])

    write_html(
        ER_DIR / "report.html",
        "ER 关系分析 · 全量报告",
        [
            ("完整 ER 关系图", '<img src="er_diagram.png" alt="ER关系图" style="max-width:900px"/>'
             '<p><a href="er_diagram.md">er_diagram.md</a> — Mermaid 可编辑版 + 字段字典 + 数据流向</p>'
             '<p><a href="relations.txt">relations.txt</a> — 关联规则文字说明</p>'),
            ("表规模与采集频率", df_to_html_table(er_stats)),
            ("关联关系", df_to_html_table(rel_table)),
            ("pref 联查全量预览", df_to_html_table(joined_pref)
             + f"<p>完整数据: <a href='join_pref_full.csv'>join_pref_full.csv</a>（{len(joined_pref)} 行）</p>"),
            ("disk 联查全量预览", df_to_html_table(joined_disk)
             + f"<p>完整数据: <a href='join_disk_full.csv'>join_disk_full.csv</a>（{len(joined_disk)} 行）</p>"),
        ],
    )
    print(f"  -> 01_er_relations/  (pref联查 {len(joined_pref)} 行, disk联查 {len(joined_disk)} 行)")


# ── 时间戳 ──────────────────────────────────────────────────────────

def analyze_timestamp(data: dict[str, pd.DataFrame]) -> None:
    pref, disk = data["pref"], data["disk"]
    TS_DIR.mkdir(parents=True, exist_ok=True)

    pref_parsed = add_parsed_time(pref)
    disk_parsed = add_parsed_time(disk)
    to_csv(pref_parsed, TS_DIR / "pref_full_parsed.csv")
    to_csv(disk_parsed, TS_DIR / "disk_full_parsed.csv")

    for name, df in [("pref", pref_parsed), ("disk", disk_parsed)]:
        unique = (
            df.drop_duplicates("ts")
            .sort_values("ts")[["ts", "utc_time", "local_time", "local_datetime", "local_date", "local_hour"]]
        )
        to_csv(unique, TS_DIR / f"timestamp_unique_{name}.csv")

    def interval_stats(df: pd.DataFrame, label: str) -> dict:
        ts_sorted = df["ts"].drop_duplicates().sort_values()
        diffs = ts_sorted.diff().dropna()
        return {
            "表": label,
            "唯一时间戳数": len(ts_sorted),
            "总行数": len(df),
            "起始时间": df["local_datetime"].min(),
            "结束时间": df["local_datetime"].max(),
            "最常见间隔(ms)": int(diffs.mode().iloc[0]) if len(diffs) else 0,
            "最小间隔(ms)": int(diffs.min()) if len(diffs) else 0,
            "最大间隔(ms)": int(diffs.max()) if len(diffs) else 0,
        }

    overview = pd.DataFrame([interval_stats(pref_parsed, "pref_tsar"), interval_stats(disk_parsed, "disk_tsar")])
    to_csv(overview, TS_DIR / "data_overview.csv")

    pref_ts = pref["ts"].drop_duplicates().sort_values()
    disk_ts = disk["ts"].drop_duplicates().sort_values()
    intervals = pd.DataFrame([
        {"表": "pref_tsar", "采样间隔(ms)": int(pref_ts.diff().dropna().mode().iloc[0]), "含义": "1小时"},
        {"表": "disk_tsar", "采样间隔(ms)": int(disk_ts.diff().dropna().mode().iloc[0]), "含义": "5分钟(稀疏单点)"},
    ])
    to_csv(intervals, TS_DIR / "sampling_interval.csv")

    # 时间轴密度图
    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=False)
    pref_hours = pref_parsed.groupby("local_date").size()
    disk_hours = disk_parsed.groupby("local_date").size()
    axes[0].bar(range(len(pref_hours)), pref_hours.values, color="#FF9800", alpha=0.8)
    axes[0].set_title(f"pref_tsar 每日记录数（全量 {len(pref)} 行）")
    axes[0].set_ylabel("行数/天")
    axes[0].set_xticks(range(len(pref_hours)))
    axes[0].set_xticklabels(pref_hours.index, rotation=45, ha="right")
    axes[0].grid(True, alpha=0.3, axis="y")

    axes[1].bar(range(len(disk_hours)), disk_hours.values, color="#2196F3", alpha=0.8)
    axes[1].set_title(f"disk_tsar 每日记录数（全量 {len(disk)} 行）")
    axes[1].set_ylabel("行数/天")
    axes[1].set_xticks(range(0, len(disk_hours), max(1, len(disk_hours) // 15)))
    axes[1].set_xticklabels(disk_hours.index[::max(1, len(disk_hours) // 15)], rotation=45, ha="right")
    axes[1].grid(True, alpha=0.3, axis="y")
    plt.tight_layout()
    fig.savefig(TS_DIR / "chart_daily_volume.png", dpi=150)
    plt.close(fig)

    # 时间戳间隔分布（disk）
    disk_diffs = disk_ts.diff().dropna() / 60_000  # 分钟
    fig2, ax = plt.subplots(figsize=(10, 4))
    ax.hist(disk_diffs, bins=50, color="#4CAF50", edgecolor="white", alpha=0.85)
    ax.set_title("disk_tsar 相邻时间戳间隔分布（分钟）")
    ax.set_xlabel("间隔（分钟）")
    ax.set_ylabel("频次")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    fig2.savefig(TS_DIR / "chart_interval_dist.png", dpi=150)
    plt.close(fig2)

    summary = f"""# 时间戳解析说明（全量）

## 输出规模
- pref_full_parsed.csv: {len(pref_parsed)} 行（全部 pref 记录 + 解析时间）
- disk_full_parsed.csv: {len(disk_parsed)} 行（全部 disk 记录 + 解析时间）
- timestamp_unique_pref.csv: {pref['ts'].nunique()} 个唯一时间戳
- timestamp_unique_disk.csv: {disk['ts'].nunique()} 个唯一时间戳

## 转换规则
- ts 为 Unix 纪元毫秒 → `pd.to_datetime(ts, unit='ms')`
- 新增字段: utc_time, local_time, local_date, local_hour, local_datetime

## 数据概览
{overview.to_string(index=False)}
"""
    (TS_DIR / "summary.txt").write_text(summary, encoding="utf-8")

    write_html(
        TS_DIR / "report.html",
        "时间戳解析 · 全量报告",
        [
            ("交互工具", '<p style="padding:14px 18px;background:#e3f2fd;border-radius:8px;border-left:4px solid #1976D2">'
             '<strong><a href="timestamp_converter.html">⏱ 时间戳解析工具</a></strong> — 输入 ts 实时查看全部转换；支持批量。</p>'),
            ("数据概览", df_to_html_table(overview)),
            ("转换示例（pref 前10行）", df_to_html_table(pref_parsed[["ts", "local_datetime", "hostid", "mod", "value"]].head(10))),
            ("全量文件下载", """<ul>
<li><a href="pref_full_parsed.csv">pref_full_parsed.csv</a> — 全部 pref 记录</li>
<li><a href="disk_full_parsed.csv">disk_full_parsed.csv</a> — 全部 disk 记录</li>
<li><a href="timestamp_unique_pref.csv">timestamp_unique_pref.csv</a> — pref 唯一时间戳</li>
<li><a href="timestamp_unique_disk.csv">timestamp_unique_disk.csv</a> — disk 唯一时间戳</li>
</ul>"""),
            ("每日数据量", '<img src="chart_daily_volume.png" alt="每日数据量"/>'),
            ("disk 时间间隔分布", '<img src="chart_interval_dist.png" alt="间隔分布"/>'),
            ("说明", '<div class="note">disk 表相邻时间戳间隔多为 5 分钟，但每条记录只含 1 个主机+1 个指标，属于稀疏采样而非整批采集。</div>'),
        ],
    )
    print(f"  -> 02_timestamp_parse/  (pref {len(pref_parsed)} 行, disk {len(disk_parsed)} 行)")


# ── 按小时汇总 ──────────────────────────────────────────────────────

def analyze_hourly(data: dict[str, pd.DataFrame]) -> None:
    host, mod, pref, disk = data["host"], data["mod"], data["pref"], data["disk"]
    HOURLY_DIR.mkdir(parents=True, exist_ok=True)

    pref_hourly = aggregate_hourly(pref)
    disk_hourly = aggregate_hourly(disk)

    pref_hourly = pref_hourly.merge(host[["hostid", "hostname", "owner"]], on="hostid")
    pref_hourly = pref_hourly.merge(mod[["mod", "type", "desc", "unit"]], on=["mod", "type"])
    disk_hourly = disk_hourly.merge(host[["hostid", "hostname", "owner"]], on="hostid")
    disk_hourly = disk_hourly.merge(mod[["mod", "type", "desc", "unit"]], on=["mod", "type"])

    to_csv(pref_hourly, HOURLY_DIR / "hourly_pref_all.csv")
    to_csv(disk_hourly, HOURLY_DIR / "hourly_disk_all.csv")

    overview = pd.DataFrame([
        {"数据集": "hourly_pref_all", "汇总行数": len(pref_hourly), "主机数": pref_hourly["hostid"].nunique(),
         "指标数": pref_hourly["mod"].nunique(), "小时数": pref_hourly["hour_ts"].nunique(),
         "sample_cnt均值": round(pref_hourly["sample_cnt"].mean(), 2)},
        {"数据集": "hourly_disk_all", "汇总行数": len(disk_hourly), "主机数": disk_hourly["hostid"].nunique(),
         "指标数": disk_hourly["mod"].nunique(), "小时数": disk_hourly["hour_ts"].nunique(),
         "sample_cnt均值": round(disk_hourly["sample_cnt"].mean(), 2)},
    ])
    to_csv(overview, HOURLY_DIR / "hourly_overview.csv")

    sample_stats = (
        disk_hourly.groupby("sample_cnt").size().reset_index(name="组合数")
        .sort_values("sample_cnt")
    )
    sample_stats["说明"] = sample_stats["sample_cnt"].apply(
        lambda x: "稀疏：该小时仅1个采样点" if x == 1 else f"该小时有{x}个采样点"
    )
    to_csv(sample_stats, HOURLY_DIR / "disk_sample_cnt_distribution.csv")

    # CPU 热力图：20 主机 × 168 小时
    cpu = pref_hourly[pref_hourly["mod"] == "cpu_usage"].copy()
    cpu["hour_idx"] = cpu["hour_ts"].astype("int64")
    pivot = cpu.pivot_table(index="hostname", columns="hour_idx", values="avg_value", aggfunc="mean")
    hour_labels = (
        pd.to_datetime(pivot.columns, unit="ms", utc=True)
        .tz_convert(TZ)
        .strftime("%m-%d %Hh")
    )
    fig, ax = plt.subplots(figsize=(16, 6))
    im = ax.imshow(pivot.values, aspect="auto", cmap="YlOrRd", vmin=0, vmax=100)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=8)
    step = max(1, len(hour_labels) // 20)
    ax.set_xticks(range(0, len(hour_labels), step))
    ax.set_xticklabels(hour_labels[::step], rotation=45, ha="right", fontsize=7)
    ax.set_title("全量 · 20台主机 CPU 使用率小时均值热力图")
    ax.set_xlabel("时间（小时）")
    plt.colorbar(im, ax=ax, label="CPU %")
    plt.tight_layout()
    fig.savefig(HOURLY_DIR / "chart_cpu_heatmap.png", dpi=150)
    plt.close(fig)

    # 全部主机 CPU 折线
    fig2, ax = plt.subplots(figsize=(14, 6))
    for hostname, grp in cpu.groupby("hostname"):
        grp = grp.sort_values("hour_ts")
        ax.plot(range(len(grp)), grp["avg_value"], linewidth=1, alpha=0.7, label=hostname)
    ax.set_title("全量 · 20台主机 CPU 使用率小时趋势")
    ax.set_ylabel("CPU %")
    ax.set_xlabel("时间序号（小时）")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=7, ncol=2)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    fig2.savefig(HOURLY_DIR / "chart_all_hosts_cpu.png", dpi=150, bbox_inches="tight")
    plt.close(fig2)

    # disk sample_cnt 分布
    fig3, ax = plt.subplots(figsize=(8, 4))
    ax.bar(sample_stats["sample_cnt"].astype(str), sample_stats["组合数"], color="#4CAF50", alpha=0.85)
    ax.set_title("disk 按小时汇总：sample_cnt 分布（全量）")
    ax.set_xlabel("每小时采样点数")
    ax.set_ylabel("主机+指标+小时 组合数")
    ax.grid(True, alpha=0.3, axis="y")
    plt.tight_layout()
    fig3.savefig(HOURLY_DIR / "chart_disk_sample_cnt.png", dpi=150)
    plt.close(fig3)

    # disk 数据最多的 TOP10 主机+指标
    top_combos = (
        disk_hourly.groupby(["hostname", "mod"], as_index=False)
        .agg(hours=("hour_ts", "nunique"), total_samples=("sample_cnt", "sum"), avg_util=("avg_value", "mean"))
        .nlargest(10, "total_samples")
    )
    to_csv(top_combos, HOURLY_DIR / "disk_top10_combos.csv")

    fig4, ax = plt.subplots(figsize=(10, 5))
    labels = [f"{r.hostname}\n{r.mod}" for r in top_combos.itertuples()]
    ax.barh(labels[::-1], top_combos["total_samples"].values[::-1], color="#2196F3", alpha=0.85)
    ax.set_title("disk 全量 · 采样点最多的 TOP10 主机+指标")
    ax.set_xlabel("总采样点数")
    plt.tight_layout()
    fig4.savefig(HOURLY_DIR / "chart_disk_top10.png", dpi=150)
    plt.close(fig4)

    # host001 多指标面板（pref 全量）
    host001 = pref_hourly[pref_hourly["hostid"] == "host001"].sort_values(["mod", "hour_ts"])
    key_metrics = ["cpu_usage", "mem_used", "net_in", "load1"]
    available = [m for m in key_metrics if m in host001["mod"].values]
    if available:
        fig5, axes = plt.subplots(len(available), 1, figsize=(14, 3 * len(available)), sharex=True)
        if len(available) == 1:
            axes = [axes]
        for ax, metric in zip(axes, available):
            sub = host001[host001["mod"] == metric]
            ax.plot(range(len(sub)), sub["avg_value"], color="#FF9800", linewidth=1.2)
            ax.set_ylabel(metric)
            ax.grid(True, alpha=0.3)
        axes[-1].set_xlabel("时间序号（小时）")
        axes[0].set_title("host001 · pref 核心指标小时趋势（全量）")
        plt.tight_layout()
        fig5.savefig(HOURLY_DIR / "chart_host001_metrics.png", dpi=150)
        plt.close(fig5)

    # ── 小时粒度 → 按天汇总（仅 pref）──────────────────────────
    granularity = pd.DataFrame([
        detect_min_granularity(pref, "pref_tsar"),
        detect_min_granularity(disk, "disk_tsar"),
    ])
    to_csv(granularity, HOURLY_DIR / "granularity_detect.csv")

    pref_daily = pd.DataFrame()
    daily_overview = pd.DataFrame()
    if granularity.loc[granularity["表"] == "pref_tsar", "可汇总为天"].iloc[0]:
        pref_daily = aggregate_daily_from_hourly(pref_hourly)
        to_csv(pref_daily, HOURLY_DIR / "daily_pref_all.csv")

        daily_overview = pd.DataFrame([{
            "数据集": "daily_pref_all",
            "汇总行数": len(pref_daily),
            "主机数": pref_daily["hostid"].nunique(),
            "指标数": pref_daily["mod"].nunique(),
            "天数": pref_daily["day_ts"].nunique(),
            "sample_cnt均值": round(pref_daily["sample_cnt"].mean(), 2),
            "hour_cnt均值": round(pref_daily["hour_cnt"].mean(), 2),
            "来源": "hourly_pref_all → 按天二次汇总",
        }])
        to_csv(daily_overview, HOURLY_DIR / "daily_overview.csv")

        cpu_daily = pref_daily[pref_daily["mod"] == "cpu_usage"].sort_values(["hostname", "day_ts"])
        fig6, ax = plt.subplots(figsize=(14, 5))
        for hostname, grp in cpu_daily.groupby("hostname"):
            ax.plot(grp["day_label"], grp["avg_value"], marker="o", linewidth=1.2, alpha=0.75, label=hostname)
        ax.set_title("pref（小时粒度）→ 按天汇总 · 20台主机 CPU 日均值")
        ax.set_ylabel("CPU %（日均）")
        ax.set_xlabel("日期")
        ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=7, ncol=2)
        ax.grid(True, alpha=0.3)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")
        plt.tight_layout()
        fig6.savefig(HOURLY_DIR / "chart_cpu_daily.png", dpi=150, bbox_inches="tight")
        plt.close(fig6)

        h1 = pref_daily[(pref_daily["hostid"] == "host001") & (pref_daily["mod"] == "cpu_usage")].sort_values("day_ts")
        if len(h1):
            fig7, ax = plt.subplots(figsize=(10, 4))
            ax.bar(h1["day_label"], h1["avg_value"], color="#FF9800", alpha=0.85, label="日均")
            ax.plot(h1["day_label"], h1["max_value"], "r--o", linewidth=1.2, markersize=4, label="日峰值")
            ax.set_title("host001 · cpu_usage 按天汇总（基于小时）")
            ax.set_ylabel("CPU %")
            ax.set_xlabel("日期")
            ax.legend()
            ax.grid(True, alpha=0.3, axis="y")
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")
            plt.tight_layout()
            fig7.savefig(HOURLY_DIR / "chart_host001_cpu_daily.png", dpi=150)
            plt.close(fig7)

    daily_section = ""
    if len(pref_daily):
        daily_section = f"""
## 按天汇总（pref，基于小时）
- daily_pref_all.csv: {len(pref_daily)} 行
- 分桶公式: day_ts = (hour_ts // 86400000) * 86400000
- sample_cnt: 当天小时采样数之和；hour_cnt: 当天有数据的小时数

{daily_overview.to_string(index=False)}
"""

    summary = f"""# 按小时 / 按天 汇总说明（全量）

## 输出规模
- hourly_pref_all.csv: {len(pref_hourly)} 行
- hourly_disk_all.csv: {len(disk_hourly)} 行

## 时间粒度检测
{granularity.to_string(index=False)}

> 仅**最小粒度为小时**的表（pref_tsar）会基于小时结果进一步汇总为天。
> disk_tsar 最小粒度为 5 分钟，不做「小时→天」二次汇总。

## 小时分桶公式
hour_ts = (ts // 3600000) * 3600000

## 汇总字段（小时）
avg_value / max_value / min_value / sample_cnt

## 概览
{overview.to_string(index=False)}

## disk sample_cnt 分布
{sample_stats.to_string(index=False)}
{daily_section}
"""
    (HOURLY_DIR / "summary.txt").write_text(summary, encoding="utf-8")

    daily_html_sections: list[tuple[str, str]] = []
    if len(pref_daily):
        daily_html_sections = [
            ("时间粒度检测", df_to_html_table(granularity)),
            ("按天汇总概览（pref）", df_to_html_table(daily_overview)),
            ("按天全量文件", """<ul>
<li><a href="daily_pref_all.csv">daily_pref_all.csv</a> — pref 小时→天 全量汇总</li>
<li><a href="granularity_detect.csv">granularity_detect.csv</a> — 粒度检测</li>
<li><a href="sql_daily_pref_all.csv">sql_daily_pref_all.csv</a> — SQL 版</li>
</ul>
<div class="note">仅最小粒度为<strong>小时</strong>的 pref_tsar 执行「小时→天」汇总。
日均值=当天各小时均值再平均；日峰值=当天各小时峰值的最大值；sample_cnt=当天小时采样数之和。</div>"""),
            ("20台主机 CPU 日均趋势", '<img src="chart_cpu_daily.png"/>'),
            ("host001 CPU 按天", '<img src="chart_host001_cpu_daily.png"/>'),
        ]

    write_html(
        HOURLY_DIR / "report.html",
        "按小时 / 按天 汇总 · 全量报告",
        [
            ("汇总概览", df_to_html_table(overview)),
            *daily_html_sections,
            ("disk sample_cnt 分布", df_to_html_table(sample_stats)),
            ("全量文件", """<ul>
<li><a href="hourly_pref_all.csv">hourly_pref_all.csv</a> — pref 全量小时汇总</li>
<li><a href="hourly_disk_all.csv">hourly_disk_all.csv</a> — disk 全量小时汇总</li>
<li><a href="disk_top10_combos.csv">disk_top10_combos.csv</a> — 采样最多的组合</li>
</ul>"""),
            ("CPU 热力图（20主机×全时段）", '<img src="chart_cpu_heatmap.png"/>'),
            ("20台主机 CPU 小时趋势", '<img src="chart_all_hosts_cpu.png"/>'),
            ("disk 采样点分布", '<img src="chart_disk_sample_cnt.png"/>'),
            ("disk TOP10 组合", '<img src="chart_disk_top10.png"/>'),
            ("host001 核心指标（小时）", '<img src="chart_host001_metrics.png"/>' if available else "<p>无可用指标</p>"),
            ("说明", '<div class="note">pref 为小时粒度：先按小时汇总，再按天汇总。disk 为分钟级稀疏采样：仅做小时汇总，不执行小时→天。</div>'),
        ],
    )
    daily_info = f", daily_pref {len(pref_daily)} 行" if len(pref_daily) else ""
    print(f"  -> 03_hourly_aggregate/  (pref小时 {len(pref_hourly)} 行, disk小时 {len(disk_hourly)} 行{daily_info})")


def main() -> None:
    print("加载全量数据...")
    data = load_data()
    total = sum(len(data[k]) for k in ("host", "mod", "pref", "disk"))
    print(f"  共 {total} 行原始记录")

    print("1. ER 关系分析...")
    analyze_er(data)

    print("2. 时间戳解析（全量）...")
    analyze_timestamp(data)

    print("3. 按小时 / 按天汇总（全量）...")
    analyze_hourly(data)

    print("\n完成。请打开各目录下的 report.html 查看可视化报告。")


if __name__ == "__main__":
    main()
