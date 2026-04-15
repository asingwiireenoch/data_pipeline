import io

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from config import get_settings
from db.models import User
from deps import get_current_user
from rate_limit import limiter
from services import s3_service
from utils.logger import get_logger
from utils.validators import validate_file_size, validate_upload_filename

router = APIRouter(tags=["upload"])
logger = get_logger(__name__)
_settings = get_settings()


@router.post("/file")
@limiter.limit(_settings.rate_limit_upload)
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    current: User = Depends(get_current_user),
):
    ok, msg = validate_upload_filename(file.filename or "")
    if not ok:
        raise HTTPException(400, msg)
    data = await file.read()
    ok_size, err = validate_file_size(len(data))
    if not ok_size:
        raise HTTPException(400, err)
    try:
        key = s3_service.upload_fileobj(
            io.BytesIO(data),
            msg,
            content_type=file.content_type,
        )
    except ValueError as e:
        raise HTTPException(503, str(e))
    except Exception as e:
        logger.exception("S3 upload failed")
        raise HTTPException(502, f"Upload failed: {e}") from e
    return {"message": "Uploaded", "key": key, "relative_key": msg}


@router.get("/files")
async def list_files(current: User = Depends(get_current_user)):
    try:
        return {"files": s3_service.list_raw_objects()}
    except Exception as e:
        logger.exception("S3 list failed")
        raise HTTPException(502, str(e)) from e


@router.delete("/file/{name:path}")
async def delete_file(name: str, current: User = Depends(get_current_user)):
    try:
        s3_service.delete_object(name)
    except Exception as e:
        logger.exception("S3 delete failed")
        raise HTTPException(502, str(e)) from e
    return {"message": "Deleted", "key": name}
