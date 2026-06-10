"""Tests for file validation and storage service."""
from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile

from app.core.config import Settings
from app.services.storage import save_upload_file


class TestMagicBytes:
    """H-3: magic-bytes validation should reject non-image files."""

    @pytest.fixture(autouse=True)
    def setup(self, tmp_path):
        self.settings = Settings(
            upload_dir=tmp_path / "uploads",
            output_dir=tmp_path / "outputs",
        )

    def _upload(self, filename: str, content: bytes, content_type: str):
        return UploadFile(filename=filename, file=BytesIO(content), headers={"content-type": content_type})

    def test_valid_jpeg_saved(self, sample_jpeg: bytes):
        file = self._upload("test.jpg", sample_jpeg, "image/jpeg")
        name, path = save_upload_file(file, self.settings)
        assert name.endswith(".jpg")
        assert path.exists()
        assert path.read_bytes()[:3] == b"\xff\xd8\xff"

    def test_valid_png_saved(self, sample_png: bytes):
        file = self._upload("test.png", sample_png, "image/png")
        name, path = save_upload_file(file, self.settings)
        assert path.exists()
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    def test_non_image_bytes_rejected(self, non_image_bytes: bytes):
        """Text disguised as image/jpeg must be rejected by magic-bytes check."""
        file = self._upload("evil.jpg", non_image_bytes, "image/jpeg")
        with pytest.raises(HTTPException) as exc:
            save_upload_file(file, self.settings)
        assert exc.value.status_code == 400
        assert "图片" in exc.value.detail

    def test_wrong_content_type_rejected(self, sample_jpeg: bytes):
        """Content-Type check is the first layer."""
        file = self._upload("test.pdf", sample_jpeg, "application/pdf")
        with pytest.raises(HTTPException) as exc:
            save_upload_file(file, self.settings)
        assert exc.value.status_code == 400

    def test_empty_file_rejected(self):
        file = self._upload("empty.jpg", b"", "image/jpeg")
        with pytest.raises(HTTPException) as exc:
            save_upload_file(file, self.settings)
        assert exc.value.status_code == 400
