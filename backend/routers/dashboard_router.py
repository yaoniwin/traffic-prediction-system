import time
from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db
from auth import get_current_user
from models import User

router = APIRouter()


@router.get("/kpi")
async def get_kpi(
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    row = db.execute(text("""
        SELECT AVG(avg_speed) AS avg_speed,
               COUNT(DISTINCT roadsect_id) AS road_count,
               SUM(total_flow) AS data_count
        FROM road_daily_stats WHERE date = :d
    """), {"d": date}).fetchone()

    cong = db.execute(text("""
        SELECT AVG(jam_speed / NULLIF(avg_speed, 0)) AS ci
        FROM road_daily_stats WHERE date = :d AND avg_speed > 0
    """), {"d": date}).fetchone()

    return {
        "avg_speed": round(row[0], 2) if row[0] else 0,
        "congestion_index": round(cong[0], 2) if cong and cong[0] else 0,
        "road_count": row[1] or 0,
        "data_count": row[2] or 0,
        "date": date,
    }


@router.get("/district-ranking")
async def get_district_ranking(
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    rows = db.execute(text("""
        SELECT district, AVG(jam_speed / NULLIF(avg_speed, 0)) AS congestion_idx, AVG(avg_speed) AS avg_speed
        FROM road_daily_stats WHERE date = :d AND avg_speed > 0
        GROUP BY district ORDER BY congestion_idx DESC
    """), {"d": date}).fetchall()
    return [
        {"district": r[0], "congestion_index": round(r[1], 2), "avg_speed": round(r[2], 2)}
        for r in rows
    ]


@router.get("/high-pressure-roads")
async def get_high_pressure_roads(
    date: str = Query(None),
    limit: int = Query(20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    rows = db.execute(text("""
        SELECT road_name, direction, district, jam_speed, avg_speed,
               jam_speed / NULLIF(avg_speed, 0) AS pressure_idx
        FROM road_daily_stats
        WHERE date = :d AND avg_speed < jam_speed AND avg_speed > 0
        ORDER BY pressure_idx DESC LIMIT :lim
    """), {"d": date, "lim": limit}).fetchall()

    return [
        {"rank": i + 1, "road_name": r[0], "direction": r[1], "district": r[2],
         "jam_speed": round(r[3], 1), "avg_speed": round(r[4], 2), "pressure_index": round(r[5], 2)}
        for i, r in enumerate(rows)
    ]


@router.get("/alerts")
async def get_realtime_alerts(
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    rows = db.execute(text("""
        SELECT road_name, direction, district, jam_speed, avg_speed,
               jam_speed / NULLIF(avg_speed, 0) AS pressure_idx
        FROM road_daily_stats
        WHERE date = :d AND avg_speed < jam_speed AND avg_speed > 0
        ORDER BY pressure_idx DESC LIMIT 50
    """), {"d": date}).fetchall()

    alerts = []
    for r in rows:
        pidx = round(r[5], 2)
        if pidx >= 2.0:
            level, level_text = "red", "红色预警"
        elif pidx >= 1.5:
            level, level_text = "orange", "橙色预警"
        else:
            level, level_text = "yellow", "黄色预警"
        alerts.append({
            "road_name": r[0], "direction": r[1], "district": r[2],
            "jam_speed": round(r[3], 1), "avg_speed": round(r[4], 2),
            "pressure_index": pidx, "level": level, "level_text": level_text,
            "message": f"[{r[2]}] {r[0]}({r[1]}) 当前速度{round(r[4],1)}km/h, 低于阈值{round(r[3],1)}km/h, {level_text}",
        })
    return alerts


@router.get("/flow-distribution")
async def get_flow_distribution(
    date: str = Query(None),
    dimension: str = Query("type"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM period_type_daily")).fetchone()
        date = row[0] if row else "2018-04-19"

    if dimension == "district":
        rows = db.execute(text("""
            SELECT period, district AS dim, total_flow
            FROM period_district_daily WHERE date = :d ORDER BY period, district
        """), {"d": date}).fetchall()
    else:
        type_map = {"1": "高速公路", "2": "主干道", "3": "次干道", "4": "支路"}
        rows = db.execute(text("""
            SELECT period, CAST(road_type AS TEXT) AS dim, total_flow
            FROM period_type_daily WHERE date = :d ORDER BY period, road_type
        """), {"d": date}).fetchall()

    type_map = {"1": "高速公路", "2": "主干道", "3": "次干道", "4": "支路"}
    periods_set, dims = set(), {}
    for r in rows:
        period, dim_key = r[0], (type_map.get(r[1], r[1]) if dimension == "type" else r[1])
        periods_set.add(period)
        dims.setdefault(dim_key, {})[period] = r[2]

    periods = sorted(periods_set)
    series = [{"name": dn, "data": [pd.get(p, 0) for p in periods]} for dn, pd in dims.items()]
    time_labels = [f"{(p-1)*5//60:02d}:{(p-1)*5%60:02d}" for p in periods]
    return {"time_labels": time_labels, "series": series}


@router.get("/health")
async def get_road_network_health(
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    rows = db.execute(text("""
        SELECT roadsect_id, jam_speed, avg_speed FROM road_daily_stats WHERE date = :d
    """), {"d": date}).fetchall()

    smooth = slow = congested = serious = 0
    for r in rows:
        s, j = (r[2] or 0), r[1]
        if s >= j * 1.5: smooth += 1
        elif s >= j: slow += 1
        elif s >= j * 0.6: congested += 1
        else: serious += 1

    total = smooth + slow + congested + serious
    health_score = round(100 - (congested + serious * 2) / max(total, 1) * 100, 1) if total else 0
    return {"smooth": smooth, "slow": slow, "congested": congested, "serious": serious,
            "total": total, "health_score": max(health_score, 0)}


@router.get("/dates")
async def get_available_dates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.execute(text("SELECT DISTINCT date FROM road_daily_stats ORDER BY date")).fetchall()
    return [r[0] for r in rows]


@router.get("/hourly-speeds")
async def get_hourly_speeds(
    date: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.execute(text("""
        SELECT district, CAST((period - 1) / 12 AS INTEGER) AS hour, ROUND(AVG(avg_speed), 1)
        FROM period_district_daily WHERE date = :date AND avg_speed IS NOT NULL
        GROUP BY district, hour ORDER BY district, hour
    """), {"date": date})
    return [{"district": district, "hour": hour, "speed": speed} for district, hour, speed in rows]
