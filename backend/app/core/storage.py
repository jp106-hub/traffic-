import os
from pathlib import Path
from typing import Optional
from app.core.config import settings

BASE_STORAGE_DIR = Path(__file__).resolve().parent.parent.parent / "storage" / "reports"
BASE_STORAGE_DIR.mkdir(parents=True, exist_ok=True)


class StorageManager:
    def __init__(self):
        self.local_dir = BASE_STORAGE_DIR
        self.s3_bucket = getattr(settings, "AWS_S3_BUCKET", "") or os.getenv("AWS_S3_BUCKET", "")
        self.s3_client = None

        if self.s3_bucket:
            try:
                import boto3
                self.s3_client = boto3.client(
                    "s3",
                    aws_access_key_id=getattr(settings, "AWS_ACCESS_KEY_ID", "") or os.getenv("AWS_ACCESS_KEY_ID"),
                    aws_secret_access_key=getattr(settings, "AWS_SECRET_ACCESS_KEY", "") or os.getenv("AWS_SECRET_ACCESS_KEY"),
                    region_name=getattr(settings, "AWS_REGION", "us-east-1") or os.getenv("AWS_REGION", "us-east-1"),
                )
            except Exception:
                self.s3_client = None

    def save_file(self, filename: str, content: bytes | str) -> str:
        """
        Saves file to S3 if configured, otherwise to local storage directory.
        Returns the relative/stored path string.
        """
        if isinstance(content, str):
            content_bytes = content.encode("utf-8")
        else:
            content_bytes = content

        # Always save a local copy as backup and fast download
        local_file_path = self.local_dir / filename
        with open(local_file_path, "wb") as f:
            f.write(content_bytes)

        if self.s3_client and self.s3_bucket:
            try:
                s3_key = f"reports/{filename}"
                self.s3_client.put_object(
                    Bucket=self.s3_bucket,
                    Key=s3_key,
                    Body=content_bytes,
                )
                return f"s3://{self.s3_bucket}/{s3_key}"
            except Exception as e:
                print(f"[Storage] S3 upload error: {e}. Falling back to local storage.")

        return str(local_file_path)

    def get_file_bytes(self, file_path: str) -> Optional[bytes]:
        """
        Reads file content as bytes from local disk or S3.
        """
        if file_path.startswith("s3://") and self.s3_client:
            try:
                parts = file_path[5:].split("/", 1)
                bucket = parts[0]
                key = parts[1]
                response = self.s3_client.get_object(Bucket=bucket, Key=key)
                return response["Body"].read()
            except Exception as e:
                print(f"[Storage] S3 read error: {e}")

        # Check local file
        path = Path(file_path)
        if not path.is_absolute():
            path = self.local_dir / file_path
        if path.exists() and path.is_file():
            with open(path, "rb") as f:
                return f.read()

        # Check if basename exists in storage
        base_path = self.local_dir / Path(file_path).name
        if base_path.exists() and base_path.is_file():
            with open(base_path, "rb") as f:
                return f.read()

        return None

    def get_local_path(self, file_path: str) -> Optional[str]:
        """
        Returns local filesystem path for FastAPI FileResponse.
        """
        path = Path(file_path)
        if path.exists() and path.is_file():
            return str(path)
        base_path = self.local_dir / Path(file_path).name
        if base_path.exists() and base_path.is_file():
            return str(base_path)
        return None


storage_manager = StorageManager()
