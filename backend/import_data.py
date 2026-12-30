import os
import csv
import sqlite3
from sqlalchemy import text
from database import engine, raw_engine, SessionLocal
from models import Base, User, SysConfig, RoadAttr, RoadSpeed, Prediction


DB_PATH = os.path.join(os.path.dirname(__file__), "traffic.db")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

ATTR_COLUMNS = [
    "roadsect_name", "roadsect_to", "roadsect_id", "road_no",
    "roadsect_from", "dirname", "jam_speed", "sect10",
    "type", "sect10_name", "roadlength",
]

ATTR_HEADER_MAP = {
    "ROADSECT_NAME": "roadsect_name", "ROADSECT_TO": "roadsect_to",
    "ROADSECT_ID": "roadsect_id", "ROAD_NO": "road_no",
    "ROADSECT_FROM": "roadsect_from", "DIRNAME": "dirname",
    "JAM_SPEED": "jam_speed", "SECT10": "sect10",
    "TYPE": "type", "SECT10_NAME": "sect10_name",
    "ROADLENGTH": "roadlength",
}

SPEED_COLUMNS = ["golen", "roadsect_id", "period", "gocount", "time", "gotime"]


def init_db():
    Base.metadata.create_all(bind=engine, tables=[User.__table__, SysConfig.__table__, RoadAttr.__table__])
    _ensure_user_schema()
    ensure_traffic_data()
    _ensure_default_config()


def _ensure_user_schema():
    with engine.begin() as conn:
        cols = [
            r[1]
            for r in conn.execute(text("PRAGMA table_info(users)")).fetchall()
        ]
        if "status" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN status VARCHAR(20) DEFAULT 'active'"))
        if "last_login" not in cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN last_login VARCHAR(30)"))
        conn.execute(text("UPDATE users SET status = 'active' WHERE status IS NULL OR status = ''"))


def _ensure_default_config():
    db = SessionLocal()
    try:
        defaults = {
            "map_center_lng": "114.0579", "map_center_lat": "22.5431",
            "map_zoom": "11", "map_theme": "dark",
            "alert_yellow_threshold": "1.0", "alert_orange_threshold": "1.5",
            "alert_red_threshold": "2.0", "top_n": "20", "refresh_interval": "300",
        }
        for key, value in defaults.items():
            existing = db.query(SysConfig).filter(SysConfig.key == key).first()
            if not existing:
                db.add(SysConfig(key=key, value=value))
        db.commit()
    finally:
        db.close()


def import_csv_data():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM road_attr")
    attr_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM road_speed")
    speed_count = cursor.fetchone()[0]

    if attr_count > 0 and speed_count > 0:
        print(f"[IMPORT] 数据已存在: road_attr={attr_count}, road_speed={speed_count}")
        conn.close()
        return

    # Import road_attr.csv
    attr_path = os.path.join(DATA_DIR, "road_attr.csv")
    if os.path.exists(attr_path) and attr_count == 0:
        print("[IMPORT] 正在导入 road_attr.csv ...")
        with open(attr_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = []
            for row in reader:
                mapped = {ATTR_HEADER_MAP[k]: v for k, v in row.items() if k in ATTR_HEADER_MAP}
                rows.append(tuple(mapped[c] for c in ATTR_COLUMNS))

        placeholders = ",".join(["?"] * len(ATTR_COLUMNS))
        col_str = ",".join(ATTR_COLUMNS)
        cursor.executemany(f"INSERT INTO road_attr ({col_str}) VALUES ({placeholders})", rows)
        conn.commit()
        print(f"[IMPORT] road_attr.csv 导入完成: {len(rows)} 条")

    # Import road_speed.csv
    speed_path = os.path.join(DATA_DIR, "road_speed.csv")
    if os.path.exists(speed_path) and speed_count == 0:
        print("[IMPORT] 正在导入 road_speed.csv (分块处理) ...")
        placeholders = ",".join(["?"] * len(SPEED_COLUMNS))
        col_str = ",".join(SPEED_COLUMNS)
        insert_sql = f"INSERT INTO road_speed ({col_str}) VALUES ({placeholders})"

        total = 0
        batch = []
        batch_size = 100000

        with open(speed_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Skip the first unnamed index column
                golen = float(row.get("GOLEN", 0))
                roadsect_id = int(row.get("ROADSECT_ID", 0))
                period = int(row.get("PERIOD", 0))
                gocount = int(row.get("GOCOUNT", 0))
                time_val = row.get("TIME", "")
                gotime = float(row.get("GOTIME", 0))
                batch.append((golen, roadsect_id, period, gocount, time_val, gotime))

                if len(batch) >= batch_size:
                    cursor.executemany(insert_sql, batch)
                    total += len(batch)
                    print(f"  已导入 {total} 条...")
                    batch = []

            if batch:
                cursor.executemany(insert_sql, batch)
                total += len(batch)

        conn.commit()
        print(f"[IMPORT] road_speed.csv 导入完成: {total} 条")

    # Create indexes
    print("[IMPORT] 创建索引...")
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_speed_roadsect ON road_speed(roadsect_id)",
        "CREATE INDEX IF NOT EXISTS idx_speed_time ON road_speed(time)",
        "CREATE INDEX IF NOT EXISTS idx_speed_roadsect_time ON road_speed(roadsect_id, time)",
        "CREATE INDEX IF NOT EXISTS idx_speed_period ON road_speed(period)",
        "CREATE INDEX IF NOT EXISTS idx_attr_type ON road_attr(type)",
        "CREATE INDEX IF NOT EXISTS idx_attr_road_no ON road_attr(road_no)",
    ]
    for idx_sql in indexes:
        cursor.execute(idx_sql)
    conn.commit()
    conn.close()
    print("[IMPORT] 数据导入和索引创建完成")


def generate_predictions():
    """Generate sample prediction data from historical data for demo purposes."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM predictions")
    count = cursor.fetchone()[0]
    if count > 0:
        print(f"[PREDICT] 预测数据已存在: {count} 条")
        conn.close()
        return

    print("[PREDICT] 正在生成预测数据...")
    cursor.execute("""
        SELECT roadsect_id, period, time, golen, gotime, gocount
        FROM road_speed
        WHERE time IN (
            SELECT DISTINCT time FROM road_speed ORDER BY time DESC LIMIT 2
        )
    """)
    rows = cursor.fetchall()

    import random
    rng = random.Random(42)
    batch = []
    for row in rows:
        roadsect_id, period, time_str, golen, gotime, gocount = row
        if gotime and gotime > 0:
            actual_speed = golen / (gotime / 3600) / 1000
        else:
            actual_speed = 30.0

        noise = rng.uniform(0.85, 1.15)
        predicted_speed = round(actual_speed * noise, 2)
        confidence = round(rng.uniform(0.75, 0.95), 4)
        batch.append((roadsect_id, period, time_str, predicted_speed, gocount, confidence))

    cursor.executemany(
        "INSERT INTO predictions (roadsect_id, period, time, predicted_speed, predicted_gocount, confidence) VALUES (?, ?, ?, ?, ?, ?)",
        batch,
    )
    conn.commit()
    conn.close()
    print(f"[PREDICT] 预测数据生成完成: {len(batch)} 条")


def ensure_traffic_data():
    """Create raw tables first, then build the four read models in one transaction."""
    tables = {"road_daily_stats", "period_type_daily", "period_district_daily", "prediction_daily_stats"}
    with engine.connect() as conn:
        existing = set(conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table'").scalars())
    if tables <= existing and os.path.isfile(DB_PATH):
        return
    if tables & existing:
        raise RuntimeError("本地数据库不完整，请检查并备份 agg.db 和 traffic.db 后重新初始化。")

    Base.metadata.create_all(bind=raw_engine, tables=[RoadAttr.__table__, RoadSpeed.__table__, Prediction.__table__])
    import_csv_data()
    with sqlite3.connect(DB_PATH) as raw:
        for name in ("road_attr", "road_speed"):
            if not raw.execute(f"SELECT 1 FROM {name} LIMIT 1").fetchone():
                raise RuntimeError(f"缺少 {name} 数据。首次使用请运行 python setup_local.py --demo")
    raw.close()
    generate_predictions()

    with sqlite3.connect(engine.url.database) as conn:
        conn.execute("ATTACH DATABASE ? AS raw", (DB_PATH,))
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(f"INSERT INTO road_attr ({','.join(ATTR_COLUMNS)}) SELECT {','.join(ATTR_COLUMNS)} FROM raw.road_attr")
        conn.execute("""
            CREATE TEMP VIEW samples AS
            SELECT s.roadsect_id, substr(s.time, 1, 10) AS date, s.period,
                   3.6 * s.golen / NULLIF(s.gotime, 0) AS speed, s.gocount,
                   a.sect10_name AS district, a.type AS road_type, a.jam_speed,
                   a.roadsect_name AS road_name, a.dirname AS direction, a.roadlength
            FROM raw.road_speed s JOIN main.road_attr a USING (roadsect_id)
        """)
        conn.execute("""
            CREATE TABLE road_daily_stats AS
            SELECT roadsect_id, date, AVG(speed) AS avg_speed, SUM(gocount) AS total_flow,
                   COUNT(*) AS sample_count, district, road_type, jam_speed, road_name, direction, roadlength
            FROM samples GROUP BY date, roadsect_id
        """)
        for table, dimension in [("period_type_daily", "road_type"), ("period_district_daily", "district")]:
            conn.execute(f"""
                CREATE TABLE {table} AS
                SELECT date, period, {dimension}, SUM(gocount) AS total_flow, AVG(speed) AS avg_speed
                FROM samples GROUP BY date, period, {dimension}
            """)
            conn.execute(f"CREATE INDEX idx_{table} ON {table}(date, period)")
        conn.execute("""
            CREATE TABLE prediction_daily_stats AS
            SELECT p.roadsect_id, substr(p.time, 1, 10) AS date,
                   AVG(p.predicted_speed) AS avg_predicted_speed, MIN(p.predicted_speed) AS min_predicted_speed,
                   SUM(p.predicted_gocount) AS total_flow, AVG(p.confidence) AS avg_confidence,
                   a.sect10_name AS district, a.type AS road_type, a.jam_speed,
                   a.roadsect_name AS road_name, a.dirname AS direction
            FROM raw.predictions p JOIN main.road_attr a USING (roadsect_id)
            GROUP BY date, p.roadsect_id
        """)
        conn.execute("CREATE INDEX idx_road_daily_date_id ON road_daily_stats(date, roadsect_id)")
        conn.execute("CREATE INDEX idx_prediction_daily_date_id ON prediction_daily_stats(date, roadsect_id)")
