import asyncio
import io
import logging
from datetime import timedelta

from minio import Minio
from minio.error import S3Error

from reports.config.config import AppSettings
from reports.ports.object_storage import ObjectStoragePort

logger = logging.getLogger(__name__)


class MinioObjectStorage(ObjectStoragePort):
    def __init__(self, settings: AppSettings):
        self._settings = settings
        self._client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
            region=settings.MINIO_REGION,
        )
        self._public_client = Minio(
            settings.MINIO_PUBLIC_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
            region=settings.MINIO_REGION,
        )
        self._bucket = settings.MINIO_BUCKET

    def _ensure_bucket_sync(self) -> None:
        try:
            if not self._client.bucket_exists(self._bucket):
                self._client.make_bucket(self._bucket)
        except S3Error:
            logger.exception("Failed to ensure MinIO bucket %s", self._bucket)
            raise

    def _put_sync(self, object_key: str, data: bytes, content_type: str) -> None:
        self._ensure_bucket_sync()
        self._client.put_object(
            bucket_name=self._bucket,
            object_name=object_key,
            data=io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )

    def _presign_sync(self, object_key: str, ttl_seconds: int) -> str:
        return self._public_client.presigned_get_object(
            bucket_name=self._bucket,
            object_name=object_key,
            expires=timedelta(seconds=ttl_seconds),
        )

    async def upload_bytes(
        self,
        object_key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> None:
        await asyncio.to_thread(self._put_sync, object_key, data, content_type)

    async def presigned_get(self, object_key: str, ttl_seconds: int) -> str:
        return await asyncio.to_thread(self._presign_sync, object_key, ttl_seconds)
