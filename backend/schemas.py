from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Any


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)
    phone: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=72)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    name: str
    email: str
    role: str
    phone: Optional[str] = None


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., max_length=72)


class AdminTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    name: str
    email: str


class AccidentRecordCreate(BaseModel):
    latitude: float
    longitude: float
    severity: str
    accident_date: Optional[str] = None
    accident_time: Optional[str] = None


class AccidentRecordOut(BaseModel):
    id: int
    latitude: float
    longitude: float
    severity: str
    accident_date: Optional[str] = None
    accident_time: Optional[str] = None
    source: str

    class Config:
        from_attributes = True


class ReportCreate(BaseModel):
    latitude: float
    longitude: float
    severity: str
    description: Optional[str] = ""
    accident_datetime: Optional[str] = None


class ZoneOut(BaseModel):
    id: int
    cluster_id: int
    centroid_lat: float
    centroid_lon: float
    radius_meters: float
    polygon: List[List[float]]
    accident_count: int
    area_sq_km: float
    risk_score: str
    density: float


class AnalyticsSummary(BaseModel):
    total_accidents: int
    high_risk_zones: int
    pending_reports: int
    zones_total: int
