import io

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import cache, schemas, token_gen
from .database import get_db
from .models import QRCode, Scan
from .url_validator import InvalidURLError, validate_and_normalize

router = APIRouter()


def _base_url(request: Request) -> str:
    return str(request.base_url).rstrip("/")


def _short_url(request: Request, token: str) -> str:
    return f"{_base_url(request)}/r/{token}"


def _image_url(request: Request, token: str) -> str:
    return f"{_base_url(request)}/api/qr/{token}/image"


def _to_create_response(request: Request, qr: QRCode) -> schemas.QRCodeCreateResponse:
    return schemas.QRCodeCreateResponse(
        token=qr.token,
        short_url=_short_url(request, qr.token),
        qr_code_url=_image_url(request, qr.token),
        original_url=qr.original_url,
        created_at=qr.created_at,
        updated_at=qr.updated_at,
    )


def _to_response(request: Request, qr: QRCode) -> schemas.QRCodeResponse:
    return schemas.QRCodeResponse(
        token=qr.token,
        short_url=_short_url(request, qr.token),
        qr_code_url=_image_url(request, qr.token),
        original_url=qr.original_url,
        is_deleted=qr.is_deleted,
        created_at=qr.created_at,
        updated_at=qr.updated_at,
    )


@router.post("/api/qr/create", response_model=schemas.QRCodeCreateResponse)
def create_qr_code(
    payload: schemas.QRCodeCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    try:
        normalized = validate_and_normalize(payload.url)
    except InvalidURLError as e:
        raise HTTPException(status_code=422, detail=str(e))

    token = token_gen.generate_token(db, normalized)
    qr = QRCode(token=token, original_url=normalized, is_deleted=False)
    db.add(qr)
    db.commit()
    db.refresh(qr)
    return _to_create_response(request, qr)


@router.get("/api/qr/{token}", response_model=schemas.QRCodeResponse)
def get_qr_code(token: str, request: Request, db: Session = Depends(get_db)):
    qr = db.query(QRCode).filter(QRCode.token == token).first()
    if not qr:
        raise HTTPException(status_code=404, detail="Not found")
    return _to_response(request, qr)


@router.get("/api/qr/{token}/image")
def get_qr_code_image(
    token: str,
    request: Request,
    border: int = 4,
    size: int = 256,
    color: str = "black",
    db: Session = Depends(get_db),
):
    # TODO: cap border/size to safe ranges; validate color is a recognized name or hex.
    qr_row = db.query(QRCode).filter(QRCode.token == token).first()
    if not qr_row:
        raise HTTPException(status_code=404, detail="Not found")

    short = _short_url(request, token)

    qr = qrcode.QRCode(border=border)
    qr.add_data(short)
    qr.make(fit=True)
    img = qr.make_image(fill_color=color, back_color="white").convert("RGB")
    img = img.resize((size, size))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")


@router.patch("/api/qr/{token}", response_model=schemas.QRCodeResponse)
def update_qr_code(
    token: str,
    payload: schemas.QRCodeUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    qr = db.query(QRCode).filter(QRCode.token == token).first()
    if not qr:
        raise HTTPException(status_code=404, detail="Not found")
    if qr.is_deleted:
        raise HTTPException(status_code=410, detail="Gone")

    try:
        normalized = validate_and_normalize(payload.url)
    except InvalidURLError as e:
        raise HTTPException(status_code=422, detail=str(e))

    qr.original_url = normalized
    db.commit()
    db.refresh(qr)

    cache.set_redirect(token, normalized)
    return _to_response(request, qr)


@router.delete("/api/qr/{token}", response_model=schemas.DeleteResponse)
def delete_qr_code(token: str, db: Session = Depends(get_db)):
    qr = db.query(QRCode).filter(QRCode.token == token).first()
    if not qr:
        raise HTTPException(status_code=404, detail="Not found")

    qr.is_deleted = True
    db.commit()
    cache.delete_redirect(token)
    return schemas.DeleteResponse(status="deleted")


def _record_scan(db: Session, token: str) -> None:
    db.add(Scan(token=token))
    db.commit()


@router.get("/r/{token}")
def redirect(token: str, db: Session = Depends(get_db)):
    # 1. Warm cache first — Redis stores only redirect targets for active tokens.
    cached = cache.get_redirect(token)
    if cached:
        _record_scan(db, token)
        return RedirectResponse(url=cached, status_code=status.HTTP_302_FOUND)

    # 2. Cache miss → look up in DB.
    qr = db.query(QRCode).filter(QRCode.token == token).first()

    # 3. Token does not exist → 404.
    if not qr:
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    # 4. Token soft-deleted → 410. Do not cache tombstones.
    if qr.is_deleted:
        return Response(status_code=status.HTTP_410_GONE)

    # 5. Active token → repopulate cache, log scan, then 302.
    cache.set_redirect(token, qr.original_url)
    _record_scan(db, token)
    return RedirectResponse(url=qr.original_url, status_code=status.HTTP_302_FOUND)


@router.get(
    "/api/qr/{token}/analytics",
    response_model=schemas.AnalyticsResponse,
)
def get_analytics(token: str, db: Session = Depends(get_db)):
    qr = db.query(QRCode).filter(QRCode.token == token).first()
    if not qr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    # Aggregate scan counts grouped by UTC date.
    day = func.strftime("%Y-%m-%d", Scan.scanned_at)
    rows = (
        db.query(day.label("day"), func.count(Scan.id).label("n"))
        .filter(Scan.token == token)
        .group_by(day)
        .order_by(day)
        .all()
    )
    buckets = [schemas.ScanBucket(date=row.day, count=row.n) for row in rows]
    return schemas.AnalyticsResponse(
        token=token,
        total_scans=sum(b.count for b in buckets),
        scans_by_day=buckets,
    )
