from sqlalchemy import Column, Integer, String, Float, Text
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(20), default="user")
    created_at = Column(String(30))
    status = Column(String(20), default="active")
    last_login = Column(String(30))


class RoadAttr(Base):
    __tablename__ = "road_attr"

    id = Column(Integer, primary_key=True, autoincrement=True)
    roadsect_name = Column(String(100))
    roadsect_to = Column(String(100))
    roadsect_id = Column(Integer, unique=True, nullable=False, index=True)
    road_no = Column(Integer)
    roadsect_from = Column(String(100))
    dirname = Column(String(20))
    jam_speed = Column(Float)
    sect10 = Column(Integer)
    type = Column(Integer)
    sect10_name = Column(String(50), index=True)
    roadlength = Column(Float)


class RoadSpeed(Base):
    __tablename__ = "road_speed"

    id = Column(Integer, primary_key=True, autoincrement=True)
    golen = Column(Float)
    roadsect_id = Column(Integer, nullable=False, index=True)
    period = Column(Integer)
    gocount = Column(Integer)
    time = Column(String(30), index=True)
    gotime = Column(Float)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    roadsect_id = Column(Integer, nullable=False, index=True)
    period = Column(Integer)
    time = Column(String(30), index=True)
    predicted_speed = Column(Float)
    predicted_gocount = Column(Integer)
    confidence = Column(Float, default=0.0)


class SysConfig(Base):
    __tablename__ = "sys_config"

    key = Column(String(100), primary_key=True)
    value = Column(Text)
