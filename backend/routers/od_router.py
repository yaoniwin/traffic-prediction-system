from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db
from auth import get_current_user
from models import User

router = APIRouter()

DISTRICT_COORDS = {
    "福田区": [114.0579, 22.5431], "罗湖区": [114.1312, 22.5482],
    "南山区": [113.9305, 22.5333], "盐田区": [114.2361, 22.5572],
    "宝安区": [113.8830, 22.5553], "龙岗区": [114.2461, 22.7200],
    "龙华区": [114.0375, 22.6550], "坪山区": [114.3473, 22.7075],
    "光明新区": [113.9360, 22.7495], "大鹏新区": [114.4753, 22.5940],
}


@router.get("/matrix")
async def get_od_matrix(
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    district_rows = db.execute(text("""
        SELECT district, SUM(total_flow) AS total_flow
        FROM road_daily_stats WHERE date = :d GROUP BY district ORDER BY total_flow DESC
    """), {"d": date}).fetchall()

    districts = [r[0] for r in district_rows]
    district_flow = {r[0]: r[1] for r in district_rows}
    total_all = sum(district_flow.values()) or 1

    matrix = []
    for o in districts:
        row_data = []
        for d in districts:
            if o == d: row_data.append(0)
            else: row_data.append(int(district_flow[o] * district_flow[d] / total_all * 0.3))
        matrix.append(row_data)

    lines = []
    for i, o in enumerate(districts):
        for j, d in enumerate(districts):
            if i < j and matrix[i][j] > 0:
                lines.append({
                    "from": o, "to": d,
                    "from_coord": DISTRICT_COORDS.get(o, [0, 0]),
                    "to_coord": DISTRICT_COORDS.get(d, [0, 0]),
                    "flow": matrix[i][j],
                })

    return {"districts": districts, "matrix": matrix, "lines": lines, "district_flow": district_flow}


@router.get("/trace/{roadsect_id}")
async def get_road_trace(
    roadsect_id: int,
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not date:
        row = db.execute(text("SELECT MAX(date) FROM road_daily_stats")).fetchone()
        date = row[0] if row else "2018-04-19"

    current = db.execute(
        text("SELECT roadsect_name, roadsect_from, roadsect_to, dirname, sect10_name, jam_speed, road_no, roadlength FROM road_attr WHERE roadsect_id = :rid"),
        {"rid": roadsect_id},
    ).fetchone()
    if not current:
        return {"error": "路段不存在"}

    # Use road_daily_stats for upstream/downstream (much faster)
    upstream = db.execute(text("""
        SELECT s.roadsect_id, s.road_name, s.direction, s.district, s.avg_speed, s.total_flow
        FROM road_daily_stats s
        JOIN road_attr ra ON s.roadsect_id = ra.roadsect_id
        WHERE s.date = :d AND ra.roadsect_to = :fp
    """), {"d": date, "fp": current[1]}).fetchall()

    downstream = db.execute(text("""
        SELECT s.roadsect_id, s.road_name, s.direction, s.district, s.avg_speed, s.total_flow
        FROM road_daily_stats s
        JOIN road_attr ra ON s.roadsect_id = ra.roadsect_id
        WHERE s.date = :d AND ra.roadsect_from = :tp
    """), {"d": date, "tp": current[2]}).fetchall()

    def fmt(rows):
        return [{"roadsect_id": r[0], "road_name": r[1], "direction": r[2], "district": r[3],
                 "avg_speed": round(r[4], 2) if r[4] else 0, "total_flow": r[5] or 0} for r in rows]

    cur_stat = db.execute(text("""
        SELECT avg_speed, total_flow FROM road_daily_stats WHERE roadsect_id = :rid AND date = :d
    """), {"rid": roadsect_id, "d": date}).fetchone()

    return {
        "current": {
            "roadsect_id": roadsect_id, "road_name": current[0], "from": current[1], "to": current[2],
            "direction": current[3], "district": current[4], "jam_speed": current[5],
            "road_no": current[6], "length": current[7],
            "avg_speed": round(cur_stat[0], 2) if cur_stat and cur_stat[0] else 0,
            "total_flow": cur_stat[1] if cur_stat else 0,
        },
        "upstream": fmt(upstream), "downstream": fmt(downstream),
    }


@router.get("/report/{roadsect_id}")
async def get_trace_report(
    roadsect_id: int,
    date: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    trace_data = await get_road_trace(roadsect_id, date, db, current_user)
    if "error" in trace_data: return trace_data

    current = trace_data["current"]
    upstream = trace_data["upstream"]
    total_upstream = sum(u["total_flow"] for u in upstream)

    sources = []
    for u in upstream:
        pct = round(u["total_flow"] / total_upstream * 100, 1) if total_upstream else 0
        sources.append({**u, "percentage": pct})
    sources.sort(key=lambda x: x["percentage"], reverse=True)

    is_congested = current["avg_speed"] < current["jam_speed"]
    pidx = round(current["jam_speed"] / current["avg_speed"], 2) if current["avg_speed"] > 0 else 0

    return {
        "road_info": current, "is_congested": is_congested, "pressure_index": pidx,
        "upstream_sources": sources, "downstream_list": trace_data["downstream"],
        "total_upstream_flow": total_upstream,
        "total_downstream_flow": sum(d["total_flow"] for d in trace_data["downstream"]),
        "summary": f"路段 {current['road_name']}({current['direction']}) 位于 {current['district']}，"
                   f"当前平均速度 {current['avg_speed']}km/h，{'拥堵' if is_congested else '畅通'}，"
                   f"高压指数 {pidx}。上游共 {len(upstream)} 条路段汇入，总流量 {total_upstream}；"
                   f"下游共 {len(trace_data['downstream'])} 条路段分流。",
    }
