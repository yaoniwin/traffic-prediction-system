from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from database import engine
from import_data import init_db
from routers import (
    auth_router,
    dashboard_router,
    flow_router,
    prediction_router,
    od_router,
    admin_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not Path(engine.url.database).is_file():
        raise RuntimeError("请先在 backend 目录运行 python setup_local.py --demo 或 python setup_local.py")
    init_db()
    yield


app = FastAPI(title="交通预警系统", version="1.0.0", lifespan=lifespan)

app.include_router(auth_router.router, prefix="/api/auth", tags=["认证"])
app.include_router(dashboard_router.router, prefix="/api/dashboard", tags=["综合态势"])
app.include_router(flow_router.router, prefix="/api/flow", tags=["流量统计"])
app.include_router(prediction_router.router, prefix="/api/prediction", tags=["智能预测"])
app.include_router(od_router.router, prefix="/api/od", tags=["路径溯源"])
app.include_router(admin_router.router, prefix="/api/admin", tags=["系统管理"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
