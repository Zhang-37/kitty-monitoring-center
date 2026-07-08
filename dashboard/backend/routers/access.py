from __future__ import annotations

import os
import socket
from pathlib import Path

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["access"])

DASHBOARD_DIR = Path(__file__).resolve().parent.parent.parent
TUNNEL_URL_FILE = DASHBOARD_DIR / ".tunnel-url"


def _guess_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def _normalize_mobile_url(base: str) -> str:
    base = base.strip().rstrip("/")
    if base.endswith("/mobile"):
        return base
    return f"{base}/mobile"


@router.get("/mobile-access")
def mobile_access():
    """返回手机扫码访问地址（公网隧道优先，其次局域网）。"""
    env_url = os.getenv("MOBILE_PUBLIC_URL", "").strip()
    if env_url:
        return {
            "url": _normalize_mobile_url(env_url),
            "mode": "env",
            "ready": True,
            "hint": "使用环境变量 MOBILE_PUBLIC_URL 配置的公网地址",
        }

    if TUNNEL_URL_FILE.exists():
        raw = TUNNEL_URL_FILE.read_text(encoding="utf-8-sig").strip()
        if raw:
            return {
                "url": _normalize_mobile_url(raw),
                "mode": "tunnel",
                "ready": True,
                "hint": "公网隧道已就绪，手机可用流量扫码访问",
            }

    lan = _guess_lan_ip()
    return {
        "url": f"http://{lan}:5173/mobile",
        "mode": "lan",
        "ready": False,
        "hint": "当前为局域网地址，需同一 WiFi。跨网访问请运行 start-tunnel.bat",
    }
