from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db
from auth import get_current_user
from models import User

router = APIRouter()


@router.get("/multi-dimension")
async def get_multi_dimension_flow(
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM period_type_daily")).fetchone()
        date = row[0] if row else "2018-04-19"

    rows = db.execute(text("""
        SELECT period, road_type, total_flow, avg_speed
        FROM period_type_daily WHERE date = :d ORDER BY period, road_type
    """), {"d": date}).fetchall()

    type_names = {1: "高速公路", 2: "主干道", 3: "次干道", 4: "支路"}
    periods_data = {}
    for r in rows:
        periods_data.setdefault(r[0], {})[type_names.get(r[1], f"类型{r[1]}")] = {
            "flow": r[2] or 0, "speed": round(r[3], 2) if r[3] else 0
        }

    periods = sorted(periods_data.keys())
    time_labels = [f"{(p-1)*5//60:02d}:{(p-1)*5%60:02d}" for p in periods]
    tnames = ["高速公路", "主干道", "次干道", "支路"]

    flow_series = [{"name": tn, "data": [periods_data.get(p, {}).get(tn, {}).get("flow", 0) for p in periods]} for tn in tnames]
    speed_series = [{"name": tn, "data": [periods_data.get(p, {}).get(tn, {}).get("speed", 0) for p in periods]} for tn in tnames]
    total_series = {"name": "总量", "data": [sum(periods_data.get(p, {}).get(tn, {}).get("flow", 0) for tn in tnames) for p in periods]}

    return {"time_labels": time_labels, "flow_series": flow_series, "speed_series": speed_series, "total_series": total_series}


@router.get("/region-compare")
async def get_region_compare(
    date: str = Query(None),
    metric: str = Query("flow"),
    compare_dates: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    dates = [date]
    if compare_dates:
        dates.extend([d.strip() for d in compare_dates.split(",") if d.strip()])

    results = []
    for d in dates:
        if metric == "speed":
            sql = text("SELECT district, AVG(avg_speed) AS val FROM road_daily_stats WHERE date=:d AND avg_speed>0 GROUP BY district ORDER BY val DESC")
        elif metric == "congestion":
            sql = text("SELECT district, AVG(jam_speed/NULLIF(avg_speed,0)) AS val FROM road_daily_stats WHERE date=:d AND avg_speed>0 GROUP BY district ORDER BY val DESC")
        else:
            sql = text("SELECT district, SUM(total_flow) AS val FROM road_daily_stats WHERE date=:d GROUP BY district ORDER BY val DESC")
        rows = db.execute(sql, {"d": d}).fetchall()
        results.append({"date": d, "data": [{"district": r[0], "value": round(r[1], 2) if r[1] else 0} for r in rows]})

    return {"metric": metric, "results": results}


@router.get("/road-health")
async def get_road_health(
    date: str = Query(None),
    district: str = Query(None),
    road_type: int = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    conditions, params = ["date = :d"], {"d": date}
    if district:
        conditions.append("district = :dist")
        params["dist"] = district
    if road_type:
        conditions.append("road_type = :rt")
        params["rt"] = road_type
    where = " AND ".join(conditions)

    rows = db.execute(text(f"""
        SELECT road_name, direction, district, road_type, jam_speed, avg_speed, total_flow
        FROM road_daily_stats WHERE {where} ORDER BY avg_speed ASC
    """), params).fetchall()

    type_names = {1: "高速公路", 2: "主干道", 3: "次干道", 4: "支路"}
    smooth = slow = congested = serious = 0
    road_details = []

    for r in rows:
        speed = round(r[5], 2) if r[5] else 0
        jam = r[4]
        if speed >= jam * 1.5: st = "畅通"; smooth += 1
        elif speed >= jam: st = "缓行"; slow += 1
        elif speed >= jam * 0.6: st = "拥堵"; congested += 1
        else: st = "严重拥堵"; serious += 1

        road_details.append({
            "road_name": r[0], "direction": r[1], "district": r[2],
            "road_type": type_names.get(r[3], f"类型{r[3]}"), "jam_speed": round(jam, 1),
            "avg_speed": speed, "total_flow": r[6] or 0, "status": st,
        })

    return {
        "summary": {"smooth": smooth, "slow": slow, "congested": congested, "serious": serious},
        "most_congested": road_details[:20],
        "most_smooth": road_details[-20:][::-1],
        "all_roads": road_details,
    }
