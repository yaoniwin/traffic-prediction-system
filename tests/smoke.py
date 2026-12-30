"""Exercise a fresh installation without touching the developer's data or accounts."""
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient


def check_demo(folder: Path):
    source = Path(__file__).resolve().parents[1] / "backend"
    backend = folder / "backend"
    for path in [*source.glob("*.py"), *source.glob("routers/*.py")]:
        target = backend / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)

    password = secrets.token_urlsafe(24)
    env = {**os.environ, "TRAFFIC_ADMIN_PASSWORD": password, "PYTHONUTF8": "1"}
    command = [sys.executable, "setup_local.py", "--demo"]
    subprocess.run(command, cwd=backend, env=env, check=True)
    assert subprocess.run(command, cwd=backend, env=env, capture_output=True).returncode != 0

    sys.path.insert(0, str(backend))
    from database import SessionLocal, engine, raw_engine
    from main import app
    from models import SysConfig

    with SessionLocal() as db:
        # Existing installations may still have private settings in SQLite.
        db.add(SysConfig(key="amap_secret", value=secrets.token_hex(16)))
        db.commit()

    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        assert client.get("/api/dashboard/kpi").status_code == 401
        login = client.post("/api/auth/login", json={"username": "admin", "password": password})
        client.headers["Authorization"] = "Bearer " + login.json()["access_token"]

        def read(path):
            response = client.get("/api/" + path)
            assert response.status_code == 200, path
            return response.json()

        assert "amap_secret" not in read("admin/config")
        assert client.put("/api/admin/config", json={"amap_secret": ""}).status_code == 400
        assert read("admin/stats")["road_speed_count"] == 46080
        assert read("admin/data-quality")["road_speed"]["total"] == 46080
        assert read("admin/speeds")["total"] == 46080
        assert read("dashboard/kpi")["road_count"] == 80
        assert len(read("dashboard/hourly-speeds?date=2018-04-19")) == 240
        assert len(read("flow/multi-dimension")["time_labels"]) == 288
        assert len(read("prediction/road/39210")["predicted_speed"]) == 576
        assert read("prediction/alerts")
        assert len(read("prediction/heatmap?period=24")) == 80
        assert read("prediction/overview")["alert_road_count"] <= 80
        assert len(read("od/matrix")["districts"]) == 10
        assert read("od/report/39210")["upstream_sources"]
    engine.dispose()
    raw_engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check_demo(Path(tmp))
    print("Demo smoke test passed.")
