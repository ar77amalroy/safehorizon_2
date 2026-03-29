import json
import os
from datetime import date, datetime, time
from typing import List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from database import engine, SessionLocal

# Load environment variables from .env file
load_dotenv()

import models
import schemas
from auth_utils import (
    create_access_token,
    get_current_admin,
    get_current_user,
    get_db,
    hash_password,
    verify_password,
)
from ml_service import full_pipeline, import_csv_to_db, run_dbscan_zones

app = FastAPI(title="Safe Horizon API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

models.Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def startup_bootstrap():
    db = SessionLocal()
    try:
        email = os.getenv("SAFEHORIZON_ADMIN_EMAIL", "admin@safehorizon.com")
        pw = os.getenv("SAFEHORIZON_ADMIN_PASSWORD", "Admin@123")
        if not db.query(models.Admin).filter(models.Admin.email == email).first():
            db.add(
                models.Admin(
                    name="System Admin",
                    email=email,
                    password_hash=hash_password(pw),
                )
            )
            db.commit()
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/register", response_model=schemas.TokenResponse)
def register(req: schemas.RegisterRequest, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == req.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = models.User(
        name=req.name,
        email=req.email,
        phone=req.phone,
        password_hash=hash_password(req.password),
        role="USER",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(req.email, "USER", "user")
    return schemas.TokenResponse(
        access_token=token,
        name=user.name,
        email=user.email,
        role=user.role,
        phone=user.phone,
    )


@app.post("/login", response_model=schemas.TokenResponse)
def login(req: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    token = create_access_token(user.email, user.role, "user")
    return schemas.TokenResponse(
        access_token=token,
        name=user.name,
        email=user.email,
        role=user.role,
        phone=user.phone,
    )


@app.post("/admin/login", response_model=schemas.AdminTokenResponse)
def admin_login(req: schemas.AdminLoginRequest, db: Session = Depends(get_db)):
    admin = db.query(models.Admin).filter(models.Admin.email == req.email).first()
    if not admin or not verify_password(req.password, admin.password_hash):
        raise HTTPException(status_code=401, detail="Invalid admin credentials")
    token = create_access_token(admin.email, "admin", "admin")
    return schemas.AdminTokenResponse(
        access_token=token,
        name=admin.name,
        email=admin.email,
    )


@app.get("/me", response_model=dict)
def me(user: models.User = Depends(get_current_user)):
    return {
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
        "profile_image": user.profile_image,
        "role": user.role,
    }


@app.post("/generate-zones")
def generate_zones(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        result = full_pipeline(db)
        return result
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/reimport-csv")
def reimport_csv_only(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    try:
        n = import_csv_to_db(db)
        return {"csv_rows_imported": n}
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/admin/regenerate-zones")
def regenerate_zones_only(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return run_dbscan_zones(db)


def _zones_to_schema(db: Session) -> List[schemas.ZoneOut]:
    rows = db.query(models.Zone, models.RiskScore).join(models.RiskScore).all()
    out: List[schemas.ZoneOut] = []
    for z, r in rows:
        poly = json.loads(z.polygon_json)
        out.append(
            schemas.ZoneOut(
                id=z.id,
                cluster_id=z.cluster_id,
                centroid_lat=z.centroid_lat,
                centroid_lon=z.centroid_lon,
                radius_meters=z.radius_meters,
                polygon=poly,
                accident_count=z.accident_count,
                area_sq_km=z.area_sq_km,
                risk_score=r.risk_score,
                density=r.density,
            )
        )
    return out


@app.get("/zones", response_model=List[schemas.ZoneOut])
def list_zones(db: Session = Depends(get_db)):
    return _zones_to_schema(db)


@app.get("/zones/risk-at")
def risk_at(lat: float, lon: float, db: Session = Depends(get_db)):
    """Highest-risk octagon zone containing the point (for alerts)."""
    from ml_service import haversine_m, point_in_octagon

    best = None
    rows = db.query(models.Zone, models.RiskScore).join(models.RiskScore).all()
    for z, r in rows:
        ring = json.loads(z.polygon_json)
        inside = point_in_octagon(lat, lon, ring)
        if not inside:
            continue
        d = haversine_m(z.centroid_lat, z.centroid_lon, lat, lon)
        order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "VERY_HIGH": 4}
        if best is None or order.get(r.risk_score, 0) > order.get(best["risk_score"], 0):
            best = {
                "zone_id": z.id,
                "risk_score": r.risk_score,
                "distance_m": d,
            }
    return best or {"risk_score": None, "zone_id": None}


@app.post("/report")
async def create_report(
    latitude: float = Form(...),
    longitude: float = Form(...),
    severity: str = Form(...),
    description: str = Form(""),
    accident_datetime: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    print(f"Received report from {user.email}: {severity} at {latitude},{longitude}")
    image_path = None
    if image and image.filename:
        safe = os.path.basename(image.filename)
        fname = f"{user.id}_{datetime.utcnow().timestamp()}_{safe}"
        fpath = os.path.join(UPLOAD_DIR, fname)
        with open(fpath, "wb") as f:
            f.write(await image.read())
        image_path = fpath.replace("\\", "/")

    final_description = f"Date/Time: {accident_datetime}\n{description}" if accident_datetime else description

    rep = models.AccidentReport(
        user_id=user.id,
        latitude=latitude,
        longitude=longitude,
        severity=severity[:120],
        description=final_description,
        image_path=image_path,
        status="pending",
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {"message": "Report submitted", "report_id": rep.id, "status": rep.status}


@app.get("/my-reports")
def my_reports(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reps = (
        db.query(models.AccidentReport)
        .filter(models.AccidentReport.user_id == user.id)
        .order_by(models.AccidentReport.id.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "severity": r.severity,
            "description": r.description,
            "status": r.status,
            "reported_at": r.reported_at.isoformat() if r.reported_at else None,
            "image_path": r.image_path,
        }
        for r in reps
    ]


@app.get("/admin/reports")
def admin_list_reports(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    reps = db.query(models.AccidentReport).order_by(models.AccidentReport.id.desc()).all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "severity": r.severity,
            "description": r.description,
            "status": r.status,
            "reported_at": r.reported_at.isoformat() if r.reported_at else None,
            "image_path": r.image_path,
        }
        for r in reps
    ]


@app.put("/reports/{report_id}/approve")
def approve_report(
    report_id: int,
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    r = db.query(models.AccidentReport).filter(models.AccidentReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    r.status = "approved"
    
    # Create an AccidentRecord so it contributes to hotspots
    ar = models.AccidentRecord(
        latitude=r.latitude,
        longitude=r.longitude,
        severity=r.severity,
        accident_date=r.reported_at.date() if r.reported_at else datetime.utcnow().date(),
        accident_time=r.reported_at.time() if r.reported_at else datetime.utcnow().time(),
        source="user_report"
    )
    db.add(ar)
    db.commit()
    return {"message": "approved"}


@app.put("/reports/{report_id}/reject")
def reject_report(
    report_id: int,
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    r = db.query(models.AccidentReport).filter(models.AccidentReport.id == report_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    r.status = "rejected"
    db.commit()
    return {"message": "rejected"}


def _parse_optional_date(d: Optional[str]):
    if not d:
        return None
    try:
        return datetime.fromisoformat(d).date()
    except ValueError:
        return None


def _parse_optional_time(t: Optional[str]):
    if not t:
        return None
    try:
        parts = t.split(":")
        return time(int(parts[0]), int(parts[1]) if len(parts) > 1 else 0)
    except (ValueError, IndexError):
        return None


@app.get("/admin/accidents")
def list_accidents(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 200,
):
    q = db.query(models.AccidentRecord).offset(skip).limit(min(limit, 500)).all()
    return [
        {
            "id": a.id,
            "latitude": a.latitude,
            "longitude": a.longitude,
            "severity": a.severity,
            "accident_date": a.accident_date.isoformat() if a.accident_date else None,
            "accident_time": str(a.accident_time) if a.accident_time else None,
            "source": a.source,
        }
        for a in q
    ]


@app.post("/admin/accidents")
def create_accident(
    body: schemas.AccidentRecordCreate,
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    ar = models.AccidentRecord(
        latitude=body.latitude,
        longitude=body.longitude,
        severity=body.severity[:120],
        accident_date=_parse_optional_date(body.accident_date),
        accident_time=_parse_optional_time(body.accident_time),
        source="manual",
    )
    db.add(ar)
    db.commit()
    db.refresh(ar)
    return {"id": ar.id}


@app.put("/admin/accidents/{accident_id}")
def update_accident(
    accident_id: int,
    body: schemas.AccidentRecordCreate,
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    a = db.query(models.AccidentRecord).filter(models.AccidentRecord.id == accident_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Not found")
    a.latitude = body.latitude
    a.longitude = body.longitude
    a.severity = body.severity[:120]
    a.accident_date = _parse_optional_date(body.accident_date)
    a.accident_time = _parse_optional_time(body.accident_time)
    db.commit()
    return {"message": "updated"}


@app.delete("/admin/accidents/{accident_id}")
def delete_accident(
    accident_id: int,
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    a = db.query(models.AccidentRecord).filter(models.AccidentRecord.id == accident_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Not found")
    db.delete(a)
    db.commit()
    return {"message": "deleted"}


@app.get("/admin/analytics", response_model=schemas.AnalyticsSummary)
def analytics(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_accidents = db.query(func.count(models.AccidentRecord.id)).scalar() or 0
    zones_total = db.query(func.count(models.Zone.id)).scalar() or 0
    high_risk = (
        db.query(func.count(models.RiskScore.id))
        .filter(models.RiskScore.risk_score.in_(["HIGH", "VERY_HIGH"]))
        .scalar()
        or 0
    )
    pending = (
        db.query(func.count(models.AccidentReport.id))
        .filter(models.AccidentReport.status == "pending")
        .scalar()
        or 0
    )
    return schemas.AnalyticsSummary(
        total_accidents=int(total_accidents),
        high_risk_zones=int(high_risk),
        pending_reports=int(pending),
        zones_total=int(zones_total),
    )


@app.get("/admin/zones", response_model=List[schemas.ZoneOut])
def admin_zones(
    _: models.Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return _zones_to_schema(db)


@app.delete("/users/me")
def delete_my_account(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(models.AccidentReport).filter(
        models.AccidentReport.user_id == user.id
    ).delete()
    db.delete(user)
    db.commit()
    return {"message": "deleted"}


@app.post("/upload-profile-image")
async def upload_profile_image(
    email: str = Form(...),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    if user.email != email:
        raise HTTPException(status_code=403, detail="Forbidden")
    safe = os.path.basename(image.filename or "img")
    fname = f"{user.id}_{safe}"
    fpath = os.path.join(UPLOAD_DIR, fname)
    with open(fpath, "wb") as f:
        f.write(await image.read())
    user.profile_image = fpath.replace("\\", "/")
    db.commit()
    return {"image_url": user.profile_image}
