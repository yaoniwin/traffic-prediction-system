from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db, get_raw_db
from auth import get_current_user, require_admin
from models import User, SysConfig

router = APIRouter()

PUBLIC_CONFIG = {
    "map_center_lng", "map_center_lat", "map_zoom", "map_theme",
    "alert_yellow_threshold", "alert_orange_threshold", "alert_red_threshold",
    "top_n", "refresh_interval",
}


@router.get("/stats")
async def get_data_stats(
    raw: Session = Depends(get_raw_db),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """数据统计概览"""
    road_attr_count = db.execute(text("SELECT COUNT(*) FROM road_attr")).fetchone()[0]
    road_speed_count = raw.execute(text("SELECT COUNT(*) FROM road_speed")).fetchone()[0]
    prediction_count = raw.execute(text("SELECT COUNT(*) FROM predictions")).fetchone()[0]
    user_count = db.execute(text("SELECT COUNT(*) FROM users")).fetchone()[0]

    date_range = raw.execute(text(
        "SELECT MIN(time), MAX(time) FROM road_speed"
    )).fetchone()

    return {
        "road_attr_count": road_attr_count,
        "road_speed_count": road_speed_count,
        "prediction_count": prediction_count,
        "user_count": user_count,
        "date_start": date_range[0],
        "date_end": date_range[1],
    }


@router.get("/roads")
async def query_roads(
    district: str = Query(None),
    road_type: int = Query(None),
    keyword: str = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """路段属性查询"""
    conditions = []
    params = {}

    if district:
        conditions.append("sect10_name = :district")
        params["district"] = district
    if road_type:
        conditions.append("type = :rtype")
        params["rtype"] = road_type
    if keyword:
        kw = keyword.strip()
        if kw:
            conditions.append("(roadsect_name LIKE :kw OR CAST(roadsect_id AS TEXT) LIKE :kw OR CAST(road_no AS TEXT) LIKE :kw)")
            params["kw"] = f"%{kw}%"

    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    total = db.execute(text(f"SELECT COUNT(*) FROM road_attr{where}"), params).fetchone()[0]

    offset = (page - 1) * page_size
    params["lim"] = page_size
    params["off"] = offset

    type_names = {1: "高速公路", 2: "主干道", 3: "次干道", 4: "支路"}
    rows = db.execute(
        text(f"""
            SELECT roadsect_id, roadsect_name, roadsect_from, roadsect_to,
                   dirname, jam_speed, type, sect10_name, roadlength
            FROM road_attr{where}
            ORDER BY roadsect_id
            LIMIT :lim OFFSET :off
        """),
        params,
    ).fetchall()

    data = [
        {
            "roadsect_id": r[0],
            "road_name": r[1],
            "from": r[2],
            "to": r[3],
            "direction": r[4],
            "jam_speed": r[5],
            "road_type_code": r[6],
            "road_type": type_names.get(r[6], f"类型{r[6]}"),
            "district": r[7],
            "length": r[8],
        }
        for r in rows
    ]

    return {"total": total, "page": page, "page_size": page_size, "data": data}


@router.put("/roads/{roadsect_id}")
async def update_road(
    roadsect_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """更新路段属性"""
    exists = db.execute(
        text("SELECT roadsect_id FROM road_attr WHERE roadsect_id = :rid"),
        {"rid": roadsect_id},
    ).fetchone()
    if not exists:
        raise HTTPException(status_code=404, detail="路段不存在")

    db.execute(
        text("""
            UPDATE road_attr
            SET roadsect_name = :road_name,
                roadsect_from = :road_from,
                roadsect_to = :road_to,
                dirname = :direction,
                type = :road_type,
                sect10_name = :district,
                jam_speed = :jam_speed,
                roadlength = :roadlength
            WHERE roadsect_id = :rid
        """),
        {
            "rid": roadsect_id,
            "road_name": payload.get("road_name"),
            "road_from": payload.get("from"),
            "road_to": payload.get("to"),
            "direction": payload.get("direction"),
            "road_type": payload.get("road_type_code"),
            "district": payload.get("district"),
            "jam_speed": payload.get("jam_speed"),
            "roadlength": payload.get("length"),
        },
    )
    db.commit()
    return {"message": "路段信息已更新"}


@router.delete("/roads/{roadsect_id}")
async def delete_road(
    roadsect_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """删除路段属性"""
    result = db.execute(
        text("DELETE FROM road_attr WHERE roadsect_id = :rid"),
        {"rid": roadsect_id},
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="路段不存在")
    db.commit()
    return {"message": "路段已删除"}


@router.get("/speeds")
async def query_speeds(
    roadsect_id: int = Query(None),
    date: str = Query(None),
    period_start: int = Query(None),
    period_end: int = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    raw: Session = Depends(get_raw_db),
    current_user: User = Depends(get_current_user),
):
    """速度数据查询"""
    conditions = []
    params = {}

    if roadsect_id:
        conditions.append("roadsect_id = :rid")
        params["rid"] = roadsect_id
    if date:
        conditions.append("time LIKE :dp")
        params["dp"] = f"{date}%"
    if period_start:
        conditions.append("period >= :ps")
        params["ps"] = period_start
    if period_end:
        conditions.append("period <= :pe")
        params["pe"] = period_end

    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    total = raw.execute(text(f"SELECT COUNT(*) FROM road_speed{where}"), params).fetchone()[0]

    offset = (page - 1) * page_size
    params["lim"] = page_size
    params["off"] = offset

    rows = raw.execute(
        text(f"""
            SELECT id, golen, roadsect_id, period, gocount, time, gotime
            FROM road_speed{where}
            ORDER BY time, period
            LIMIT :lim OFFSET :off
        """),
        params,
    ).fetchall()

    data = [
        {
            "id": r[0],
            "golen": round(r[1], 2),
            "roadsect_id": r[2],
            "period": r[3],
            "gocount": r[4],
            "time": r[5],
            "gotime": round(r[6], 2),
            "speed": round(r[1] / (r[6] / 3600) / 1000, 2) if r[6] and r[6] > 0 else 0,
        }
        for r in rows
    ]

    return {"total": total, "page": page, "page_size": page_size, "data": data}


@router.get("/config")
async def get_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取系统配置"""
    configs = db.query(SysConfig).filter(SysConfig.key.in_(PUBLIC_CONFIG)).all()
    return {c.key: c.value for c in configs}


@router.put("/config")
async def update_config(
    updates: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """更新系统配置"""
    if updates.keys() - PUBLIC_CONFIG:
        raise HTTPException(status_code=400, detail="不支持的配置项")
    for key, value in updates.items():
        config = db.query(SysConfig).filter(SysConfig.key == key).first()
        if config:
            config.value = str(value)
        else:
            db.add(SysConfig(key=key, value=str(value)))
    db.commit()
    return {"message": "配置已更新"}


@router.get("/districts")
async def get_districts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取所有区域列表"""
    rows = db.execute(text("SELECT DISTINCT sect10_name FROM road_attr ORDER BY sect10_name")).fetchall()
    return [r[0] for r in rows]


@router.get("/data-quality")
async def get_data_quality(
    raw: Session = Depends(get_raw_db),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """数据质量报告"""
    # 检查空值
    speed_null_gotime = raw.execute(text("SELECT COUNT(*) FROM road_speed WHERE gotime IS NULL OR gotime = 0")).fetchone()[0]
    speed_null_gocount = raw.execute(text("SELECT COUNT(*) FROM road_speed WHERE gocount IS NULL")).fetchone()[0]
    total_speed = raw.execute(text("SELECT COUNT(*) FROM road_speed")).fetchone()[0]

    attr_null_name = db.execute(text("SELECT COUNT(*) FROM road_attr WHERE roadsect_name IS NULL")).fetchone()[0]
    total_attr = db.execute(text("SELECT COUNT(*) FROM road_attr")).fetchone()[0]

    # 异常速度检测
    abnormal_speed = raw.execute(text("""
        SELECT COUNT(*) FROM road_speed WHERE gotime > 0 AND (golen / (gotime / 3600.0) / 1000.0) > 200
    """)).fetchone()[0]

    return {
        "road_speed": {
            "total": total_speed,
            "null_gotime": speed_null_gotime,
            "null_gotime_pct": round(speed_null_gotime / max(total_speed, 1) * 100, 2),
            "null_gocount": speed_null_gocount,
            "abnormal_speed": abnormal_speed,
        },
        "road_attr": {
            "total": total_attr,
            "null_name": attr_null_name,
        },
    }
