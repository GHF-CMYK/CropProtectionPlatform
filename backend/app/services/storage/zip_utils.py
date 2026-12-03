from __future__ import annotations

import os
import tempfile
import zipfile
from pathlib import Path
from typing import Iterable, List, Tuple

from ...core.config import get_settings
from ...core.errors import BadRequest
from ...core.paths import ensure_within


def create_zip_archive(members: Iterable[Tuple[Path, Path]], prefix: str = "plant_") -> Path:
    fd, name = tempfile.mkstemp(prefix=prefix, suffix=".zip")
    os.close(fd)
    archive_path = Path(name)
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for source, arcname in members:
            if source.is_dir():
                for child in source.rglob("*"):
                    if child.is_file():
                        archive.write(child, (arcname / child.relative_to(source)).as_posix())
            else:
                archive.write(source, arcname.as_posix())
    return archive_path


def safe_extract_zip(archive_path: Path, destination: Path) -> List[Path]:
    settings = get_settings()
    written: List[Path] = []
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        members = archive.infolist()
        if len(members) > settings.max_zip_members:
            raise BadRequest(f"ZIP 文件成员过多（最多 {settings.max_zip_members} 个）。")
        total = sum(max(0, member.file_size) for member in members)
        if total > settings.max_zip_uncompressed_bytes:
            raise BadRequest("ZIP 解压后体积超过限制。")
        for member in members:
            if member.is_dir():
                continue
            if member.external_attr >> 16 & 0o170000 == 0o120000:
                raise BadRequest("ZIP 中不允许包含符号链接。")
            target = ensure_within(destination, destination / member.filename)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("wb") as output:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
            written.append(target)
    return written
