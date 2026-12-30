from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

import os

DB_DIR = os.path.dirname(os.path.abspath(__file__))

# 聚合查询和账户使用 agg.db，明细查询使用 traffic.db。
SQLALCHEMY_DATABASE_URL = f"sqlite:///{os.path.join(DB_DIR, 'agg.db')}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,
)

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA cache_size=-32000")
    cursor.execute("PRAGMA temp_store=MEMORY")
    cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_raw_conn():
    """获取明细库连接。"""
    import sqlite3
    conn = sqlite3.connect(os.path.join(DB_DIR, "traffic.db"))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA read_uncommitted=ON")
    return conn


raw_engine = create_engine(f"sqlite:///{os.path.join(DB_DIR, 'traffic.db')}")
RawSession = sessionmaker(bind=raw_engine)


def get_raw_db():
    with RawSession() as session:
        yield session
