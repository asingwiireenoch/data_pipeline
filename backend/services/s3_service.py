"""Storage operations with automatic S3 -> local fallback."""
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, List, Optional

import boto3
from botocore.client import BaseClient
from botocore.exceptions import ClientError

from config import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)
_settings = get_settings()
_LOCAL_ROOT = Path(".dist/local-storage").resolve()


def _raw_prefix() -> str:
    return _settings.s3_raw_prefix.rstrip("/")


def _use_local_storage() -> bool:
    # Auto-fallback for local development when S3 is not fully configured.
    return not all(
        [
            (_settings.s3_bucket_name or "").strip(),
            (_settings.aws_access_key_id or "").strip(),
            (_settings.aws_secret_access_key or "").strip(),
        ]
    )


def is_local_storage() -> bool:
    """True when uploads land on disk under .dist/local-storage instead of S3/MinIO."""
    return _use_local_storage()


def resolve_local_raw_path(full_key: str) -> Optional[Path]:
    """
    Map stored object key (e.g. raw/file.csv) to an absolute file path when using local storage.
    Returns None if not in local mode or file is missing.
    """
    if not _use_local_storage():
        return None
    prefix = _raw_prefix()
    fk = full_key.replace("\\", "/").lstrip("/")
    if fk.startswith(prefix + "/"):
        rel = fk[len(prefix) + 1 :]
    elif fk == prefix:
        return None
    else:
        rel = fk
    p = (_LOCAL_ROOT / prefix / rel.lstrip("/")).resolve()
    return p if p.is_file() else None


def _local_full_key(relative_key: str) -> str:
    return f"{_raw_prefix()}/{relative_key.lstrip('/')}"


def _local_path_from_relative(relative_key: str) -> Path:
    return _LOCAL_ROOT / _raw_prefix() / relative_key.lstrip("/")


def _client() -> BaseClient:
    return boto3.client(
        "s3",
        region_name=_settings.aws_region,
        aws_access_key_id=_settings.aws_access_key_id or None,
        aws_secret_access_key=_settings.aws_secret_access_key or None,
        endpoint_url=_settings.s3_endpoint_url or None,
        config=boto3.session.Config(s3={"addressing_style": "path"})
        if _settings.s3_force_path_style
        else None,
    )


def upload_fileobj(fileobj: BinaryIO, key: str, content_type: str | None = None) -> str:
    full_key = f"{_raw_prefix()}/{key.lstrip('/')}"
    if _use_local_storage():
        target = _local_path_from_relative(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(fileobj.read())
        logger.warning("S3 not configured; stored locally at %s", target)
        return _local_full_key(key)

    bucket = _settings.s3_bucket_name
    extra = {}
    if content_type:
        extra["ContentType"] = content_type
    client = _client()
    if extra:
        client.upload_fileobj(fileobj, bucket, full_key, ExtraArgs=extra)
    else:
        client.upload_fileobj(fileobj, bucket, full_key)
    logger.info("Uploaded s3://%s/%s", bucket, full_key)
    return full_key


def list_raw_objects() -> List[dict]:
    if _use_local_storage():
        root = _LOCAL_ROOT / _raw_prefix()
        if not root.exists():
            return []
        out: List[dict] = []
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            rel = str(path.relative_to(root)).replace("\\", "/")
            out.append(
                {
                    "key": rel,
                    "full_key": _local_full_key(rel),
                    "size": path.stat().st_size,
                    "last_modified": datetime.fromtimestamp(
                        path.stat().st_mtime, tz=timezone.utc
                    ).isoformat(),
                }
            )
        return out

    bucket = _settings.s3_bucket_name
    prefix = _raw_prefix() + "/"
    paginator = _client().get_paginator("list_objects_v2")
    out: List[dict] = []
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            rel = key[len(prefix) :] if key.startswith(prefix) else key
            if rel:
                out.append(
                    {
                        "key": rel,
                        "full_key": key,
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"].isoformat()
                        if obj.get("LastModified")
                        else None,
                    }
                )
    return out


def delete_object(relative_key: str) -> None:
    if _use_local_storage():
        target = _local_path_from_relative(relative_key)
        if target.exists():
            target.unlink()
            logger.info("Deleted local object %s", target)
        return

    bucket = _settings.s3_bucket_name
    full_key = f"{_raw_prefix()}/{relative_key.lstrip('/')}"
    _client().delete_object(Bucket=bucket, Key=full_key)
    logger.info("Deleted s3://%s/%s", bucket, full_key)


def head_bucket() -> dict:
    """Health check for active storage backend."""
    if _use_local_storage():
        (_LOCAL_ROOT / _raw_prefix()).mkdir(parents=True, exist_ok=True)
        return {"ok": True, "backend": "local", "root": str(_LOCAL_ROOT)}

    bucket = _settings.s3_bucket_name
    try:
        _client().head_bucket(Bucket=bucket)
        backend_name = "minio" if (_settings.s3_endpoint_url or "").strip() else "s3"
        info = {"ok": True, "backend": backend_name, "bucket": bucket}
        if _settings.s3_endpoint_url:
            info["endpoint"] = _settings.s3_endpoint_url
        return info
    except ClientError as e:
        logger.warning("S3 head_bucket failed: %s", e)
        return {"ok": False, "error": str(e)}
