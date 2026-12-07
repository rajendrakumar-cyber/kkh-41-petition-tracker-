"""KKH-41: Petition Upload & Status Tracking System (Office of the Sub-Collector, Padmanabhapuram)."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_ROOT = BASE_DIR / "uploaded_petitions"
VALID_STATUSES = ("received", "allocated", "under_enquiry", "action_taken", "disposed")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Petition(Base):
    __tablename__ = "petitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    petition_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    petitioner_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    village: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="received", nullable=False, index=True)
    assigned_official: Mapped[str] = mapped_column(String(120), default="Unassigned", nullable=False, index=True)
    scan_file_path: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scan_sha256: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    ocr_excerpt: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sla_days: Mapped[int] = mapped_column(Integer, default=7, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PetitionHistory(Base):
    __tablename__ = "petition_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    petition_id: Mapped[int] = mapped_column(ForeignKey("petitions.id", ondelete="CASCADE"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    from_status: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    to_status: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    assigned_official: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    remarks: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AllocateReq(BaseModel):
    official_name: str
    actor: str = "Sub-Collector Office"
    remarks: str = ""


class StatusUpdateReq(BaseModel):
    status: str
    actor: str
    remarks: str = ""


def _try_local_ocr(image_path: Path) -> str:
    """Extract text snippet if tesseract is installed and file is an image."""
    tess = shutil.which("tesseract")
    if not tess or image_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}:
        return ""
    try:
        proc = subprocess.run([tess, str(image_path), "stdout", "--psm", "6"], capture_output=True, text=True, check=True)
        return " ".join(proc.stdout.split())[:500]
    except subprocess.CalledProcessError:
        return ""


def _seed_dummy_petitions(db: Session) -> None:
    if db.query(Petition).count() > 0:
        return
    now = utcnow()
    samples = [
        ("PAD-2026-0001", "Selvamani K", "9000000001", "Thuckalay", "Patta Transfer", "Subdivision patta name correction request", "under_enquiry", "Tahsildar Kalkulam", 11),
        ("PAD-2026-0002", "Anitha R", "9000000002", "Kuzhithurai", "Income Certificate", "Urgent college scholarship certificate verification", "allocated", "RI Vilavancode", 4),
        ("PAD-2026-0003", "Murugan S", "9000000003", "Thiruvattar", "Encroachment", "Canal bund encroachment complaint", "action_taken", "VAO Thiruvattar", 9),
        ("PAD-2026-0004", "Lakshmi N", "9000000004", "Colachel", "Disaster Relief", "Monsoon roof damage relief application", "disposed", "Special Tahsildar Relief", 2),
    ]
    for pno, name, phone, village, cat, subj, st, off, age_days in samples:
        rec_dt = now - timedelta(days=age_days)
        p = Petition(
            petition_number=pno,
            petitioner_name=name,
            phone=phone,
            village=village,
            category=cat,
            subject=subj,
            status=st,
            assigned_official=off,
            received_at=rec_dt,
            updated_at=rec_dt,
        )
        db.add(p)
        db.flush()
        db.add(PetitionHistory(petition_id=p.id, action="seeded_dummy", actor="System", to_status=st, assigned_official=off, remarks="Synthetic demo petition", created_at=rec_dt))
    db.commit()


def create_app(db_url: str | None = None, upload_root: Path | None = None) -> FastAPI:
    resolved_db = db_url or os.environ.get("KKH41_DB_URL", f"sqlite:///{BASE_DIR / 'kkh41_petitions.db'}")
    resolved_uploads = upload_root or UPLOAD_ROOT
    resolved_uploads.mkdir(parents=True, exist_ok=True)
    connect_args = {"check_same_thread": False} if resolved_db.startswith("sqlite") else {}
    engine = create_engine(resolved_db, future=True, connect_args=connect_args)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)

    with SessionLocal() as db:
        _seed_dummy_petitions(db)

    app = FastAPI(title="KKH-41 Petition Upload & Status Tracking System")

    def _serialize_petition(p: Petition, now: datetime | None = None) -> dict[str, Any]:
        ref = now or utcnow()
        rec_at = p.received_at if p.received_at.tzinfo else p.received_at.replace(tzinfo=timezone.utc)
        days_pending = max(0, (ref - rec_at).days) if p.status != "disposed" else 0
        overdue = p.status != "disposed" and days_pending > p.sla_days
        return {
            "id": p.id,
            "petition_number": p.petition_number,
            "petitioner_name": p.petitioner_name,
            "phone": p.phone,
            "village": p.village,
            "category": p.category,
            "subject": p.subject,
            "status": p.status,
            "assigned_official": p.assigned_official,
            "scan_sha256": p.scan_sha256,
            "ocr_excerpt": p.ocr_excerpt,
            "sla_days": p.sla_days,
            "days_pending": days_pending,
            "overdue_alert": overdue,
            "received_at": rec_at.isoformat(),
            "sms_preview": f"Padmanabhapuram Sub-Collector Office: Petition {p.petition_number} status is '{p.status}' (Handler: {p.assigned_official}).",
        }

    @app.get("/", response_class=HTMLResponse)
    def ui() -> str:
        return _UI_HTML

    @app.post("/api/petitions")
    async def upload_petition(
        petitioner_name: str = Form(...),
        village: str = Form(...),
        category: str = Form(...),
        subject: str = Form(...),
        phone: str = Form(""),
        sla_days: int = Form(7),
        scan: UploadFile | None = File(default=None),
    ) -> dict[str, Any]:
        with SessionLocal() as db:
            next_num = db.query(Petition).count() + 1
            petition_number = f"PAD-{utcnow().year}-{next_num:04d}"
            scan_path_str = ""
            scan_hash = ""
            ocr_text = ""

            if scan is not None and scan.filename:
                raw = await scan.read()
                scan_hash = hashlib.sha256(raw).hexdigest()
                safe_name = f"{petition_number}_{Path(scan.filename).name}"
                dest = resolved_uploads / safe_name
                dest.write_bytes(raw)
                scan_path_str = str(dest)
                ocr_text = _try_local_ocr(dest)

            p = Petition(
                petition_number=petition_number,
                petitioner_name=petitioner_name,
                phone=phone,
                village=village,
                category=category,
                subject=subject,
                status="received",
                assigned_official="Unassigned",
                scan_file_path=scan_path_str,
                scan_sha256=scan_hash,
                ocr_excerpt=ocr_text,
                sla_days=sla_days,
            )
            db.add(p)
            db.flush()
            db.add(
                PetitionHistory(
                    petition_id=p.id,
                    action="received",
                    actor="Receiving Clerk",
                    to_status="received",
                    remarks=f"Uploaded petition ({'with scan SHA-256' if scan_hash else 'manual entry'})",
                )
            )
            db.commit()
            return _serialize_petition(p)

    @app.post("/api/petitions/{petition_number}/allocate")
    def allocate_petition(petition_number: str, req: AllocateReq) -> dict[str, Any]:
        with SessionLocal() as db:
            p = db.query(Petition).filter(Petition.petition_number == petition_number).first()
            if not p:
                raise HTTPException(status_code=404, detail="Petition not found")
            prev_status = p.status
            prev_official = p.assigned_official
            action = "reallocated" if prev_official != "Unassigned" else "allocated"
            p.assigned_official = req.official_name
            if p.status == "received":
                p.status = "allocated"
            p.updated_at = utcnow()
            db.add(
                PetitionHistory(
                    petition_id=p.id,
                    action=action,
                    actor=req.actor,
                    from_status=prev_status,
                    to_status=p.status,
                    assigned_official=req.official_name,
                    remarks=req.remarks or f"Assigned from '{prev_official}' to '{req.official_name}'",
                )
            )
            db.commit()
            return _serialize_petition(p)

    @app.post("/api/petitions/{petition_number}/status")
    def update_status(petition_number: str, req: StatusUpdateReq) -> dict[str, Any]:
        if req.status not in VALID_STATUSES:
            raise HTTPException(status_code=400, detail=f"Status must be one of {VALID_STATUSES}")
        with SessionLocal() as db:
            p = db.query(Petition).filter(Petition.petition_number == petition_number).first()
            if not p:
                raise HTTPException(status_code=404, detail="Petition not found")
            prev = p.status
            p.status = req.status
            p.updated_at = utcnow()
            db.add(
                PetitionHistory(
                    petition_id=p.id,
                    action="status_update",
                    actor=req.actor,
                    from_status=prev,
                    to_status=req.status,
                    assigned_official=p.assigned_official,
                    remarks=req.remarks,
                )
            )
            db.commit()
            return _serialize_petition(p)

    @app.get("/api/petitions")
    def search_petitions(q: str = "", status: str = "", overdue_only: bool = False) -> list[dict[str, Any]]:
        with SessionLocal() as db:
            rows = db.query(Petition).order_by(Petition.id.desc()).all()
            out = []
            ql = q.strip().lower()
            for p in rows:
                item = _serialize_petition(p)
                if status and item["status"] != status:
                    continue
                if overdue_only and not item["overdue_alert"]:
                    continue
                if ql:
                    haystack = f"{item['petition_number']} {item['petitioner_name']} {item['village']} {item['subject']} {item['category']}".lower()
                    if ql not in haystack:
                        continue
                out.append(item)
            return out

    @app.get("/api/petitions/{petition_number}")
    def get_petition_detail(petition_number: str) -> dict[str, Any]:
        with SessionLocal() as db:
            p = db.query(Petition).filter(Petition.petition_number == petition_number).first()
            if not p:
                raise HTTPException(status_code=404, detail="Petition not found")
            hist = db.query(PetitionHistory).filter(PetitionHistory.petition_id == p.id).order_by(PetitionHistory.id.asc()).all()
            return {
                "petition": _serialize_petition(p),
                "history": [
                    {
                        "action": h.action,
                        "actor": h.actor,
                        "from_status": h.from_status,
                        "to_status": h.to_status,
                        "assigned_official": h.assigned_official,
                        "remarks": h.remarks,
                        "timestamp": h.created_at.isoformat(),
                    }
                    for h in hist
                ],
            }

    @app.get("/api/dashboard")
    def sub_collector_dashboard() -> dict[str, Any]:
        with SessionLocal() as db:
            items = [_serialize_petition(p) for p in db.query(Petition).all()]
            by_status = Counter(i["status"] for i in items)
            by_official = Counter(i["assigned_official"] for i in items if i["status"] != "disposed")
            by_category = Counter(i["category"] for i in items)
            overdue = [i for i in items if i["overdue_alert"]]
            return {
                "total_petitions": len(items),
                "overdue_count": len(overdue),
                "by_status": dict(by_status),
                "pending_by_official": dict(by_official),
                "by_category": dict(by_category),
                "overdue_petitions": overdue,
            }

    return app


_UI_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KKH-41 | Padmanabhapuram Sub-Collector Petition Tracker</title>
<style>
  body{font-family:system-ui,sans-serif;margin:0;background:#f1f5f9;color:#0f172a;}
  header{background:#0f2942;color:#fff;padding:14px 20px;}
  .grid{max-width:1100px;margin:16px auto;padding:0 12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:14px;}
  .card{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:14px;}
  input,select,textarea,button{width:100%;margin:5px 0;padding:8px;border:1px solid #94a3b8;border-radius:6px;box-sizing:border-box;}
  button{background:#0284c7;color:#fff;border:none;font-weight:600;cursor:pointer;}
  pre{background:#0f172a;color:#e2e8f0;padding:10px;border-radius:6px;font-size:12px;overflow-x:auto;}
</style>
</head>
<body>
<header><strong>KKH-41: Petition Upload &amp; Status Tracking System</strong> — Sub-Collector Office, Padmanabhapuram (தமிழ் / English)</header>
<div class="grid">
  <div class="card">
    <h3>1. Register Petition / மனு பதிவு</h3>
    <input id="pname" placeholder="Petitioner Name">
    <input id="village" placeholder="Village (e.g. Thuckalay)">
    <input id="cat" placeholder="Category (Patta / Relief / Encroachment)">
    <textarea id="subj" rows="2" placeholder="Subject"></textarea>
    <button onclick="addPetition()">Upload Petition</button>
    <pre id="addOut"></pre>
  </div>
  <div class="card">
    <h3>2. Sub-Collector Dashboard &amp; SLA Alerts</h3>
    <button onclick="loadDash()">Refresh Dashboard</button>
    <pre id="dashOut"></pre>
  </div>
</div>
<script>
async function addPetition(){
  const fd = new FormData();
  fd.append('petitioner_name', pname.value);
  fd.append('village', village.value);
  fd.append('category', cat.value);
  fd.append('subject', subj.value);
  const r = await fetch('/api/petitions', {method:'POST', body:fd});
  addOut.textContent = JSON.stringify(await r.json(), null, 2);
}
async function loadDash(){
  const r = await fetch('/api/dashboard');
  dashOut.textContent = JSON.stringify(await r.json(), null, 2);
}
loadDash();
</script>
</body>
</html>"""


app = create_app()
