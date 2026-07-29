"""
IQA Storage API
---------------
A tiny FastAPI service that gives the IQA web app (iqa-system.html) a real,
always-on backend: Browser (HTML/CSS/JS) -> Python (FastAPI) -> PostgreSQL.

It exposes a minimal key-value store with three keys used by the app:
  - grn-items    (JSON array of GRN line items)
  - reports      (JSON array of saved inspection reports)
  - part-master  (JSON object of part-number -> saved characteristics template)

Every browser that talks to this API sees the same data — that's what makes
the dashboard/GRN queue/reports genuinely shared across your office mates.
"""

import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.orm import sessionmaker, declarative_base

# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://user:password@localhost:5432/iqa")

# Some hosts (Render, Heroku) hand out "postgres://" — SQLAlchemy wants "postgresql://"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class KVStore(Base):
    __tablename__ = "kv_store"
    key = Column(String, primary_key=True)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = FastAPI(title="IQA Storage API")

# NOTE: allow_origins=["*"] is fine to get started, but once this is working,
# consider restricting it to the exact origin your published Claude artifact
# (or wherever you host iqa-system.html) runs on.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ValuePayload(BaseModel):
    value: str


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    """Used by the frontend to show/hide the 'not connected' banner."""
    return {"status": "ok"}


@app.get("/api/storage/{key}")
def get_value(key: str):
    db = SessionLocal()
    try:
        row = db.query(KVStore).filter(KVStore.key == key).first()
        if not row:
            raise HTTPException(status_code=404, detail="Key not found")
        return {"key": row.key, "value": row.value}
    finally:
        db.close()


@app.put("/api/storage/{key}")
def set_value(key: str, payload: ValuePayload):
    db = SessionLocal()
    try:
        row = db.query(KVStore).filter(KVStore.key == key).first()
        if row:
            row.value = payload.value
            row.updated_at = datetime.now(timezone.utc)
        else:
            row = KVStore(key=key, value=payload.value, updated_at=datetime.now(timezone.utc))
            db.add(row)
        db.commit()
        return {"key": key, "value": payload.value}
    finally:
        db.close()


@app.delete("/api/storage/{key}")
def delete_value(key: str):
    db = SessionLocal()
    try:
        row = db.query(KVStore).filter(KVStore.key == key).first()
        if row:
            db.delete(row)
            db.commit()
        return {"key": key, "deleted": True}
    finally:
        db.close()


@app.get("/api/storage")
def list_keys():
    db = SessionLocal()
    try:
        rows = db.query(KVStore.key).all()
        return {"keys": [r[0] for r in rows]}
    finally:
        db.close()
