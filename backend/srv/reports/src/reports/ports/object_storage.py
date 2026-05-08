from abc import ABC, abstractmethod


class ObjectStoragePort(ABC):
    @abstractmethod
    async def upload_bytes(
        self,
        object_key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> None: ...

    @abstractmethod
    async def presigned_get(self, object_key: str, ttl_seconds: int) -> str: ...
