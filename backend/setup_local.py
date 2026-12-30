"""Initialize a local instance without shipping accounts, CSV files or SQLite databases."""
import argparse
import csv
import math
import os
import random
from datetime import date, datetime
from getpass import getpass
from pathlib import Path

from auth import get_password_hash
from database import SessionLocal, engine
from import_data import ATTR_COLUMNS, DATA_DIR, DB_PATH, SPEED_COLUMNS, init_db
from models import User

DISTRICTS = ("福田区", "罗湖区", "南山区", "盐田区", "宝安区", "龙岗区", "龙华区", "坪山区", "光明新区", "大鹏新区")
ROADS = ("望海", "青竹", "云杉", "星湖", "新港", "明月", "松涛", "锦川")
CURVE_IDS = (39210, 39101, 417412, 417307)


def generate_demo():
    folder = Path(DATA_DIR)
    folder.mkdir(exist_ok=True)
    paths = [folder / name for name in ("road_attr.csv", "road_speed.csv", "Final_Prediction_Dashboard.csv")]
    if any(p.exists() for p in [*paths, Path(DB_PATH), Path(engine.url.database)]):
        raise SystemExit("已有本地数据，已停止以免覆盖。请在全新目录运行演示。")

    rng = random.Random(42)
    with (paths[0].open("x", newline="", encoding="utf-8") as a,
          paths[1].open("x", newline="", encoding="utf-8") as s,
          paths[2].open("x", newline="", encoding="utf-8") as c):
        attrs, speeds, curves = map(csv.writer, (a, s, c))
        attrs.writerow([key.upper() for key in ATTR_COLUMNS])
        speeds.writerow([key.upper() for key in SPEED_COLUMNS])
        curves.writerow(["RoadID", "DATETIME", "Real_Speed", "VAT_Speed"])
        for i in range(80):
            region, road = divmod(i, 8)
            rid = CURVE_IDS[i] if i < 4 else 10000 + i
            kind = road % 4
            length = rng.randint(400, 1800)
            threshold = (45, 32, 24, 18)[kind]
            name = f"{ROADS[road]}{region + 1}路"
            attrs.writerow([name, f"路口{(i+1)%80}", rid, i, f"路口{i}", "东向西",
                            threshold, region + 1, kind + 1, DISTRICTS[region], length])
            base = threshold * (0.72 + ((road * 3 + region + 4) % 8) * 0.21 + region * 0.021)
            for day in (18, 19):
                d = date(2018, 4, day).isoformat()
                for t in range(288):
                    hour = t / 12
                    shift = 0.7 * math.sin(region + day)
                    peaks = sum(math.exp(-((hour - h) / 1.65) ** 2) for h in (8.2 + shift, 17.8 - shift))
                    speed = base * (1 - (0.51 + 0.14 * math.cos(region)) * peaks) * rng.uniform(0.93, 1.07) * (1 if day == 18 else 0.94)
                    count = int((4 - kind * 0.7) * (4 + 18 * peaks + 5 * math.sin(math.pi * hour / 24)) * rng.uniform(0.85, 1.15))
                    speeds.writerow([length, rid, t + 1, count, d + " 00:00:00", round(3.6 * length / speed, 4)])
                    if rid in CURVE_IDS:
                        curves.writerow([rid, f"{d} {t//12:02d}:{t%12*5:02d}:00", round(speed, 2),
                                         round(speed * rng.uniform(0.90, 1.10), 2)])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="在空目录生成两天合成数据")
    args = parser.parse_args()
    if not args.demo and not all((Path(DATA_DIR) / name).is_file() for name in ("road_attr.csv", "road_speed.csv")):
        raise SystemExit("请先准备 data/ 下的路段属性和速度明细 CSV，或使用 --demo。")
    password = os.getenv("TRAFFIC_ADMIN_PASSWORD") or getpass("新建本地 admin 密码（至少 12 位）: ")
    if len(password.strip()) < 12 or len(password.encode()) > 72:
        raise SystemExit("密码至少 12 个字符，UTF-8 编码后最多 72 字节。")
    if args.demo:
        generate_demo()
    init_db()
    with SessionLocal() as db:
        if db.query(User).filter_by(username="admin").first():
            raise SystemExit("已存在 admin，原密码未修改。")
        db.add(User(username="admin", role="admin", status="active",
                    password_hash=get_password_hash(password),
                    created_at=datetime.now().isoformat(timespec="seconds")))
        db.commit()
    print("初始化完成，请以 admin 登录。")


if __name__ == "__main__":
    main()
