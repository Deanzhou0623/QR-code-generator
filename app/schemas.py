from datetime import datetime

from pydantic import BaseModel


class QRCodeCreate(BaseModel):
    url: str


class QRCodeUpdate(BaseModel):
    url: str


class QRCodeCreateResponse(BaseModel):
    token: str
    short_url: str
    qr_code_url: str
    original_url: str
    created_at: datetime
    updated_at: datetime


class QRCodeResponse(BaseModel):
    token: str
    short_url: str
    qr_code_url: str
    original_url: str
    is_deleted: bool
    created_at: datetime
    updated_at: datetime


class DeleteResponse(BaseModel):
    status: str


class ScanBucket(BaseModel):
    date: str
    count: int


class AnalyticsResponse(BaseModel):
    token: str
    total_scans: int
    scans_by_day: list[ScanBucket]
