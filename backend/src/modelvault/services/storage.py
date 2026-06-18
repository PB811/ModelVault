from __future__ import annotations

import shutil
from pathlib import Path
from typing import BinaryIO, Protocol

from modelvault.config import Settings


class BlobStorage(Protocol):
    def put(self, key: str, stream: BinaryIO, content_type: str | None = None) -> None:
        ...

    def open(self, key: str) -> BinaryIO:
        ...


class LocalStorage:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, key: str, stream: BinaryIO, content_type: str | None = None) -> None:
        destination = self.root / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        stream.seek(0)
        with destination.open("wb") as output:
            shutil.copyfileobj(stream, output)

    def open(self, key: str) -> BinaryIO:
        return (self.root / key).open("rb")


class S3Storage:
    def __init__(self, settings: Settings):
        import boto3
        from botocore.client import Config

        self.bucket = settings.storage_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
            region_name=settings.s3_region_name,
            config=Config(signature_version="s3v4"),
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        buckets = self.client.list_buckets().get("Buckets", [])
        if not any(bucket["Name"] == self.bucket for bucket in buckets):
            self.client.create_bucket(Bucket=self.bucket)

    def put(self, key: str, stream: BinaryIO, content_type: str | None = None) -> None:
        stream.seek(0)
        extra_args = {"ContentType": content_type} if content_type else None
        kwargs = {"ExtraArgs": extra_args} if extra_args else {}
        self.client.upload_fileobj(stream, self.bucket, key, **kwargs)

    def open(self, key: str) -> BinaryIO:
        from tempfile import SpooledTemporaryFile

        stream = SpooledTemporaryFile(max_size=64 * 1024 * 1024)
        self.client.download_fileobj(self.bucket, key, stream)
        stream.seek(0)
        return stream


def storage_key(sha256: str) -> str:
    return f"blobs/{sha256[:2]}/{sha256[2:4]}/{sha256}"


def get_storage(settings: Settings) -> BlobStorage:
    if settings.storage_backend == "local":
        return LocalStorage(settings.storage_root)
    return S3Storage(settings)
