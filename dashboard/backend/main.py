from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

# 无论从哪个目录启动，都加载 backend/.env
load_dotenv(Path(__file__).resolve().parent / ".env")

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers import access, disk, hosts, metrics, pref, summary

app = FastAPI(title="Kitty服务器监控中心 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc), "path": str(request.url.path)},
    )


app.include_router(summary.router)
app.include_router(access.router)
app.include_router(hosts.router)
app.include_router(metrics.router)
app.include_router(pref.router)
app.include_router(disk.router)


@app.get("/")
def root():
    return {"message": "Kitty服务器监控中心 API", "docs": "/docs", "database": "MySQL"}


@app.get("/health")
def health():
    from database import db_cursor

    with db_cursor() as cur:
        cur.execute("SELECT COUNT(*) AS cnt FROM host_detail")
        cnt = cur.fetchone()["cnt"]
    return {"status": "ok", "hosts": cnt}
