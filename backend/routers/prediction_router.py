import csv
import os
from collections import defaultdict
from functools import lru_cache

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db, get_raw_conn
from auth import get_current_user
from models import User

router = APIRouter()

# 固定演示路段（来自 Final_Prediction_Dashboard.csv）
DEMO_ROAD_IDS = [39210, 39101, 417412, 417307]
CSV_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "Final_Prediction_Dashboard.csv"))


@lru_cache(maxsize=1)
def _load_dashboard_csv_data():
    data_by_road_date = defaultdict(lambda: defaultdict(list))
    date_set = set()

    if not os.path.exists(CSV_PATH):
        return {"by_road_date": {}, "dates": []}

    with open(CSV_PATH, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                road_id = int(row["RoadID"])
                dt = row["DATETIME"]
                date_str = dt.split(" ")[0]
                time_str = dt.split(" ")[1][:5]
                real_speed = float(row["Real_Speed"])
                vat_speed = float(row["VAT_Speed"])
            except (KeyError, TypeError, ValueError, IndexError):
                continue

            date_set.add(date_str)
            data_by_road_date[road_id][date_str].append({
                "time": time_str,
                "actual_speed": round(real_speed, 2),
                "predicted_speed": round(vat_speed, 2),
            })

    # 按时间排序，保证前端曲线时序正确
    for road_map in data_by_road_date.values():
        for date_key, rows in road_map.items():
            rows.sort(key=lambda x: x["time"])
            road_map[date_key] = rows

    return {
        "by_road_date": {rid: dict(v) for rid, v in data_by_road_date.items()},
        "dates": sorted(date_set),
    }


@router.get("/demo-roads")
async def get_demo_roads(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """返回用于演示的固定路段"""
    if not DEMO_ROAD_IDS:
        return []

    csv_data = _load_dashboard_csv_data()
    by_road_date = csv_data["by_road_date"]
    available_ids = set(by_road_date.keys())
    road_ids = [rid for rid in DEMO_ROAD_IDS if rid in available_ids]
    if not road_ids:
        return []

    attr_placeholders = ",".join([f":id{i}" for i in range(len(road_ids))])
    params = {f"id{i}": rid for i, rid in enumerate(road_ids)}

    rows = db.execute(
        text(
            f"""
            SELECT roadsect_id, roadsect_name, dirname, sect10_name, jam_speed
            FROM road_attr
            WHERE roadsect_id IN ({attr_placeholders})
            """
        ),
        params,
    ).fetchall()

    road_info_map = {
        int(r[0]): {
            "roadsect_id": int(r[0]),
            "road_name": r[1],
            "direction": r[2],
            "district": r[3],
            "jam_speed": round(r[4], 1) if r[4] is not None else None,
        }
        for r in rows
    }

    # 固定顺序返回；若属性缺失则提供兜底显示
    result = []
    for rid in road_ids:
        if rid in road_info_map:
            result.append(road_info_map[rid])
        else:
            result.append({
                "roadsect_id": rid,
                "road_name": f"路段{rid}",
                "direction": "未知",
                "district": "未知",
                "jam_speed": None,
            })
    return result


@router.get("/demo-dates")
async def get_demo_dates(
    current_user: User = Depends(get_current_user),
):
    """返回CSV中的可选日期"""
    csv_data = _load_dashboard_csv_data()
    return csv_data["dates"]


@router.get("/overview")
async def get_prediction_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    road_count = db.execute(text("SELECT COUNT(DISTINCT roadsect_id) FROM prediction_daily_stats")).fetchone()[0]
    time_range = db.execute(text("SELECT MIN(date), MAX(date) FROM prediction_daily_stats")).fetchone()

    # Get total records from raw db
    raw_conn = get_raw_conn()
    total_records = raw_conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    raw_conn.close()

    alert_count = db.execute(text("""
        SELECT COUNT(DISTINCT roadsect_id) FROM prediction_daily_stats WHERE min_predicted_speed < jam_speed
    """)).fetchone()[0]

    avg_conf = db.execute(text("SELECT AVG(avg_confidence) FROM prediction_daily_stats")).fetchone()[0]

    return {
        "road_coverage": road_count,
        "time_start": time_range[0] if time_range else None,
        "time_end": time_range[1] if time_range else None,
        "total_records": total_records,
        "avg_confidence": round(avg_conf, 4) if avg_conf else 0,
        "alert_road_count": alert_count,
    }


@router.get("/road/{roadsect_id}")
async def get_road_prediction(
    roadsect_id: int,
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    csv_data = _load_dashboard_csv_data()
    by_road_date = csv_data["by_road_date"]
    available_dates = csv_data["dates"]
    if not available_dates:
        return {"error": "CSV中无可用日期"}

    road_info = db.execute(
        text("SELECT roadsect_name, dirname, sect10_name, jam_speed FROM road_attr WHERE roadsect_id = :rid"),
        {"rid": roadsect_id},
    ).fetchone()
    if not road_info:
        return {"error": "路段不存在"}

    road_data = by_road_date.get(roadsect_id, {})
    if date:
        day_rows = [
            {
                **r,
                "date": date,
                "label": f"{date} {r['time']}",
            }
            for r in road_data.get(date, [])
        ]
        if not day_rows:
            return {"error": f"该路段在 {date} 无CSV预测数据"}
    else:
        day_rows = []
        for d in sorted(road_data.keys()):
            day_rows.extend([
                {
                    **r,
                    "date": d,
                    "label": f"{d} {r['time']}",
                }
                for r in road_data[d]
            ])
        if not day_rows:
            return {"error": "该路段无CSV预测数据"}

    time_labels = [r["label"] for r in day_rows]
    actual_speed = [r["actual_speed"] for r in day_rows]
    predicted_speed = [r["predicted_speed"] for r in day_rows]
    empty_flow = [None for _ in day_rows]

    return {
        "road_info": {"name": road_info[0], "direction": road_info[1], "district": road_info[2], "jam_speed": road_info[3]},
        "time_labels": time_labels,
        "actual_speed": actual_speed,
        "predicted_speed": predicted_speed,
        "actual_flow": empty_flow,
        "predicted_flow": empty_flow,
    }


@router.get("/heatmap")
async def get_prediction_heatmap(
    date: str = Query(None),
    period: int = Query(None, ge=1, le=288),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM prediction_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    if period:
        raw_conn = get_raw_conn()
        rows = raw_conn.execute(
            """
            SELECT p.roadsect_id, ra.roadsect_name, ra.sect10_name,
                   AVG(p.predicted_speed) AS avg_predicted_speed,
                   ra.jam_speed,
                   ra.jam_speed / NULLIF(AVG(p.predicted_speed), 0) AS pressure_idx
            FROM predictions p
            JOIN road_attr ra ON p.roadsect_id = ra.roadsect_id
            WHERE p.time LIKE ? AND p.period = ?
            GROUP BY p.roadsect_id, ra.roadsect_name, ra.sect10_name, ra.jam_speed
            """,
            (f"{date}%", period),
        ).fetchall()
        raw_conn.close()
    else:
        rows = db.execute(text("""
            SELECT roadsect_id, road_name, district, avg_predicted_speed, jam_speed,
                   jam_speed / NULLIF(avg_predicted_speed, 0) AS pressure_idx
            FROM prediction_daily_stats WHERE date = :d
        """), {"d": date}).fetchall()

    heatmap_data = []
    for r in rows:
        pidx = round(r[5], 2) if r[5] else 0
        level = "serious" if pidx >= 2.0 else "congested" if pidx >= 1.5 else "slow" if pidx >= 1.0 else "smooth"
        heatmap_data.append({
            "roadsect_id": r[0], "road_name": r[1], "district": r[2],
            "predicted_speed": round(r[3], 2) if r[3] else 0, "jam_speed": round(r[4], 1),
            "pressure_index": pidx, "level": level,
        })
    return sorted(heatmap_data, key=lambda x: x["pressure_index"], reverse=True)


@router.get("/alerts")
async def get_prediction_alerts(
    date: str = Query(None),
    level: str = Query(None),
    district: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM prediction_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    rows = db.execute(text("""
        SELECT road_name, direction, district, jam_speed, min_predicted_speed, roadsect_id
        FROM prediction_daily_stats
        WHERE date = :d AND min_predicted_speed < jam_speed
        ORDER BY min_predicted_speed ASC
    """), {"d": date}).fetchall()

    alerts = []
    for r in rows:
        ratio = r[3] / r[4] if r[4] else 999
        if ratio >= 2.0: al, lt = "red", "红色预警"
        elif ratio >= 1.5: al, lt = "orange", "橙色预警"
        else: al, lt = "yellow", "黄色预警"

        if level and al != level: continue
        if district and r[2] != district: continue

        alerts.append({
            "roadsect_id": r[5], "road_name": r[0], "direction": r[1], "district": r[2],
            "jam_speed": round(r[3], 1), "predicted_min_speed": round(r[4], 2),
            "pressure_index": round(ratio, 2), "level": al, "level_text": lt,
            "suggestion": "建议疏导交通，关注信号灯配时优化" if al == "yellow"
                         else "建议增派交警疏导，引导车辆绕行" if al == "orange"
                         else "建议立即启动应急方案，实施交通管制",
        })
    return alerts
