"""Maintenance CLI.

Usage:
    python -m backend.app.cli copy-data [--source PATH] [--force]
    python -m backend.app.cli migrate-legacy [--source PATH] [--target PATH]
    python -m backend.app.cli verify --source PATH --target PATH
    python -m backend.app.cli reconcile-storage
    python -m backend.app.cli create-admin --username NAME --password PASS

The migration deliberately builds a *new* database instead of mutating the
legacy one. After verification, pass --replace to swap it in atomically.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from sqlalchemy.orm import Session

from .core.config import get_settings
from .core.ids import ulid
from .core.security import hash_password
from .core.time import utcnow
from .db.base import Base
from .db.engine import build_engine, clear_engine_cache, url_for
from .db.models import (
    AppSetting,
    AugmentationJob,
    AugmentationScript,
    AuthSession,
    Dataset,
    KnowledgeEntry,
    ModelAsset,
    TrainingJob,
    User,
    UserModelPreference,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"

# Foreign-key-safe copy order (parents before children).
COPY_ORDER = (
    User,
    Dataset,
    ModelAsset,
    AuthSession,
    AugmentationScript,
    KnowledgeEntry,
    TrainingJob,
    AugmentationJob,
    UserModelPreference,
    AppSetting,
)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _parse_dt(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    text = str(value).strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _connect_readonly(path: Path) -> sqlite3.Connection:
    if not path.exists():
        raise SystemExit(f"找不到数据库：{path}")
    uri = f"file:{path.as_posix()}?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    return con


def _rows(con: sqlite3.Connection, table: str) -> Iterable[sqlite3.Row]:
    return con.execute(f'SELECT * FROM "{table}"').fetchall()


def _table_names(con: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }


def _upgrade_target(target: Path) -> None:
    from alembic import command
    from alembic.config import Config

    os.environ["ALEMBIC_DB_URL"] = f"sqlite+pysqlite:///{target.as_posix()}"
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")


def _count(con: sqlite3.Connection, table: str) -> int:
    if table not in _table_names(con):
        return 0
    return int(con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])


# --------------------------------------------------------------------------- #
# migrate-legacy
# --------------------------------------------------------------------------- #
def migrate_legacy(args: argparse.Namespace) -> int:
    settings = get_settings()
    source = Path(args.source).resolve() if args.source else settings.legacy_auth_db_path
    target = Path(args.target).resolve() if args.target else settings.auth_db_path.with_suffix(".new.db")
    knowledge_source = (
        Path(args.knowledge_source).resolve()
        if args.knowledge_source
        else settings.knowledge_db_path
    )

    if source == target:
        raise SystemExit("source 与 target 不能相同；请先备份旧库，再指定新的 target。")
    if not source.exists():
        raise SystemExit(f"源数据库不存在：{source}")

    source_con = _connect_readonly(source)
    source_tables = _table_names(source_con)
    if "alembic_version" in source_tables:
        raise SystemExit("源数据库已经迁移过（存在 alembic_version），无需重复迁移。")
    if "users" not in source_tables:
        raise SystemExit("源数据库不是旧版结构（缺少 users 表）。")

    if target.exists():
        if not args.force:
            raise SystemExit(f"目标数据库已存在：{target}\n确认可覆盖请加 --force。")
        target.unlink()
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(target) + suffix)
        if sidecar.exists():
            sidecar.unlink()

    print(f"源数据库 : {source}")
    print(f"目标数据库: {target}")
    print("1/3 创建新结构 ...")
    _upgrade_target(target)

    engine = build_engine(url_for(target))
    legacy_users = {int(row["id"]): row for row in _rows(source_con, "users")}

    with Session(engine) as session:
        # users
        id_map: Dict[int, int] = {}
        for legacy_id, row in legacy_users.items():
            created = _parse_dt(row["created_at"]) or utcnow()
            user = User(
                id=legacy_id,
                legacy_id=legacy_id,
                username=str(row["username"]),
                display_name=str(row["display_name"] or row["username"]),
                password_hash=str(row["password_hash"]),
                role=str(row["role"] or "user"),
                is_disabled=bool(row["is_disabled"]) if "is_disabled" in row.keys() else False,
                is_flagged=bool(row["is_flagged"]) if "is_flagged" in row.keys() else False,
                created_at=created,
                updated_at=created,
            )
            session.add(user)
            id_map[legacy_id] = legacy_id
        session.flush()  # users must exist before FK-dependent rows

        # sessions
        if "sessions" in source_tables:
            for row in _rows(source_con, "sessions"):
                user_id = id_map.get(int(row["user_id"]))
                if not user_id:
                    continue
                created = _parse_dt(row["created_at"]) or utcnow()
                expires = _parse_dt(row["expires_at"]) or (created + timedelta(hours=settings.auth_session_hours))
                session.add(
                    AuthSession(
                        id=ulid(),
                        token_hash=str(row["token"]),
                        user_id=user_id,
                        created_at=created,
                        expires_at=expires,
                    )
                )

        # dataset ownership
        if "dataset_ownership" in source_tables:
            for row in _rows(source_con, "dataset_ownership"):
                owner_id = id_map.get(int(row["owner_user_id"]))
                if not owner_id:
                    continue
                created = _parse_dt(row["created_at"]) or utcnow()
                name = str(row["dataset_name"])
                session.add(
                    Dataset(
                        id=ulid(),
                        name=name,
                        display_name=name,
                        owner_id=owner_id,
                        visibility="public" if bool(row["is_public"]) else "private",
                        storage_dir=name,
                        created_at=created,
                        updated_at=created,
                    )
                )

        # model ownership
        if "model_ownership" in source_tables:
            for row in _rows(source_con, "model_ownership"):
                owner_id = id_map.get(int(row["owner_user_id"]))
                if not owner_id:
                    continue
                created = _parse_dt(row["created_at"]) or utcnow()
                name = str(row["model_name"])
                stem = Path(name).stem
                session.add(
                    ModelAsset(
                        id=ulid(),
                        name=name,
                        display_name=str(row["display_name"] or name),
                        owner_id=owner_id,
                        visibility="public" if bool(row["is_public"]) else "private",
                        source="legacy",
                        storage_dir=None,
                        onnx_filename=name,
                        labels_filename=f"{stem}.labels.json",
                        meta_filename=f"{stem}.meta.json",
                        created_at=created,
                        updated_at=created,
                    )
                )

        session.commit()

        print("2/3 导入知识库 ...")
        if knowledge_source.exists():
            knowledge_con = _connect_readonly(knowledge_source)
            if "knowledge_base_entries" in _table_names(knowledge_con):
                dataset_ids = {
                    row.name: row.id for row in session.query(Dataset).all()
                }
                imported = 0
                for row in _rows(knowledge_con, "knowledge_base_entries"):
                    dataset_name = str(row["dataset_name"])
                    existing = (
                        session.query(KnowledgeEntry)
                        .filter_by(
                            dataset_name=dataset_name,
                            entry_type=str(row["entry_type"]),
                            entry_key=str(row["entry_key"]),
                        )
                        .first()
                    )
                    if existing:
                        continue
                    advice = row["advice_json"]
                    try:
                        advice_value = json.loads(advice) if isinstance(advice, str) else advice
                    except (TypeError, ValueError):
                        advice_value = []
                    metadata = row["metadata_json"]
                    try:
                        metadata_value = json.loads(metadata) if isinstance(metadata, str) else metadata
                    except (TypeError, ValueError):
                        metadata_value = None
                    generated_by = row["generated_by_user_id"]
                    session.add(
                        KnowledgeEntry(
                            id=ulid(),
                            dataset_name=dataset_name,
                            dataset_id=dataset_ids.get(dataset_name),
                            entry_type=str(row["entry_type"]),
                            entry_key=str(row["entry_key"]),
                            normalized_key=str(row["normalized_key"]),
                            title=str(row["title"] or ""),
                            summary=str(row["summary"] or ""),
                            advice_json=advice_value or [],
                            source=str(row["source"] or "builtin"),
                            detail=row["detail"],
                            generation_mode=str(row["generation_mode"] or "builtin"),
                            metadata_json=metadata_value,
                            generated_by_user_id=id_map.get(int(generated_by)) if generated_by else None,
                            created_at=_parse_dt(row["created_at"]) or utcnow(),
                            updated_at=_parse_dt(row["updated_at"]) or utcnow(),
                        )
                    )
                    imported += 1
                session.commit()
                print(f"    知识条目导入：{imported}")
            knowledge_con.close()
        else:
            print(f"    知识库不存在，跳过：{knowledge_source}")

        # builtin augmentation script row
        if not session.query(AugmentationScript).filter_by(name="augment_yolo.py").first():
            session.add(
                AugmentationScript(
                    id=ulid(),
                    name="augment_yolo.py",
                    display_name="内置增强脚本",
                    version="1.0",
                    description="项目内置的图像增强脚本",
                    dataset_types_json=["通用"],
                    author="system",
                    filename="augment_yolo.py",
                    is_builtin=True,
                )
            )
            session.commit()

    print("3/3 校验 ...")
    verify_counts(source, target, knowledge_source)

    session_factory_done = True  # noqa: F841
    engine.dispose()
    source_con.close()

    if args.replace:
        _replace_target(settings.auth_db_path, target)
    else:
        print()
        print("迁移完成（未替换）。验证无误后执行：")
        print(f'  Move-Item "{target}" "{settings.auth_db_path}"   # 先自行备份旧库')
        print("或重新运行并加 --replace 由 CLI 自动备份并替换。")
    return 0


def _replace_target(auth_db: Path, target: Path) -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = auth_db.with_name(f"{auth_db.name}.bak-{stamp}")
    if auth_db.exists():
        os.replace(auth_db, backup)
    for suffix in ("-wal", "-shm"):
        sidecar = Path(str(auth_db) + suffix)
        if sidecar.exists():
            sidecar.unlink()
    os.replace(target, auth_db)
    clear_engine_cache()
    print(f"已替换：{auth_db}")
    print(f"旧库备份：{backup}")


# --------------------------------------------------------------------------- #
# verify
# --------------------------------------------------------------------------- #
def verify_counts(source: Path, target: Path, knowledge_source: Optional[Path] = None) -> bool:
    source_con = _connect_readonly(source)
    target_con = _connect_readonly(target)
    pairs = [
        ("users", "users"),
        ("sessions", "sessions"),
        ("dataset_ownership", "datasets"),
        ("model_ownership", "model_assets"),
    ]
    ok = True
    for source_table, target_table in pairs:
        source_count = _count(source_con, source_table)
        target_count = _count(target_con, target_table)
        flag = "OK" if source_count == target_count else "DIFF"
        if source_count != target_count:
            ok = False
        print(f"  {source_table:22s} {source_count:6d} -> {target_table:18s} {target_count:6d}  [{flag}]")
    if knowledge_source and knowledge_source.exists():
        knowledge_con = _connect_readonly(knowledge_source)
        source_count = _count(knowledge_con, "knowledge_base_entries")
        target_count = _count(target_con, "knowledge_entries")
        if source_count != target_count:
            ok = False
        print(f"  {'knowledge_base_entries':22s} {source_count:6d} -> {'knowledge_entries':18s} {target_count:6d}  [{'OK' if source_count == target_count else 'DIFF'}]")
        knowledge_con.close()
    source_con.close()
    target_con.close()
    return ok


# --------------------------------------------------------------------------- #
# reconcile-storage
# --------------------------------------------------------------------------- #
def reconcile_storage(_args: argparse.Namespace) -> int:
    settings = get_settings()
    engine = build_engine(settings.database_url, settings.database_connect_timeout)
    models_dir = settings.models_dir
    datasets_dir = settings.annotation_datasets_root

    with Session(engine) as session:
        users = {user.id: user for user in session.query(User).all()}
        assets = session.query(ModelAsset).all()
        by_name = {asset.name: asset for asset in assets}

        # fill storage_dir for registered assets
        for asset in assets:
            if asset.storage_dir and Path(asset.storage_dir).exists():
                continue
            owner = users.get(asset.owner_id)
            candidates = [models_dir / asset.name]
            if owner:
                candidates.extend(
                    [
                        models_dir / "users" / owner.username / asset.visibility / asset.name,
                        models_dir / "users" / owner.username / "public" / asset.name,
                        models_dir / "users" / owner.username / "private" / asset.name,
                    ]
                )
            match = next((path for path in candidates if path.is_file()), None)
            if match is None:
                for path in models_dir.rglob(asset.name):
                    if path.is_file():
                        match = path
                        break
            if match:
                asset.storage_dir = str(match.parent)
                asset.onnx_filename = match.name
                stem = match.stem
                labels = match.with_name(f"{stem}.labels.json")
                meta = match.with_name(f"{stem}.meta.json")
                if labels.exists():
                    asset.labels_filename = labels.name
                if meta.exists():
                    asset.meta_filename = meta.name
                asset.size_bytes = match.stat().st_size
                print(f"  model {asset.name} -> {match}")

        # register orphan ONNX files
        primary_admin = (
            session.query(User).filter(User.role == "admin").order_by(User.created_at).first()
        )
        if primary_admin and models_dir.exists():
            for path in models_dir.rglob("*.onnx"):
                if path.name in by_name:
                    continue
                if any(part in {"assets"} for part in path.parts):
                    continue
                visibility = "public" if "public" in path.parts else "private"
                asset = ModelAsset(
                    id=ulid(),
                    name=path.name,
                    display_name=path.stem,
                    owner_id=primary_admin.id,
                    visibility=visibility,
                    source="legacy",
                    storage_dir=str(path.parent),
                    onnx_filename=path.name,
                    labels_filename=f"{path.stem}.labels.json",
                    meta_filename=f"{path.stem}.meta.json",
                    size_bytes=path.stat().st_size,
                )
                session.add(asset)
                by_name[path.name] = asset
                print(f"  + orphan model {path.name} -> {path.parent}")

        # datasets
        for dataset in session.query(Dataset).all():
            if not dataset.storage_dir:
                dataset.storage_dir = dataset.name
            if not (datasets_dir / dataset.storage_dir).exists():
                print(f"  ! dataset dir missing: {datasets_dir / dataset.storage_dir}")

        # builtin script
        if not session.query(AugmentationScript).filter_by(name="augment_yolo.py").first():
            session.add(
                AugmentationScript(
                    id=ulid(),
                    name="augment_yolo.py",
                    display_name="内置增强脚本",
                    version="1.0",
                    description="项目内置的图像增强脚本",
                    dataset_types_json=["通用"],
                    author="system",
                    filename="augment_yolo.py",
                    is_builtin=True,
                )
            )

        session.commit()

    engine.dispose()
    print("存储登记完成。")
    return 0


# --------------------------------------------------------------------------- #
# create-admin
# --------------------------------------------------------------------------- #
def reset_password(args: argparse.Namespace) -> int:
    from sqlalchemy import delete

    settings = get_settings()
    if len(args.password) < settings.password_min_length:
        raise SystemExit(f"密码至少 {settings.password_min_length} 位。")
    engine = build_engine(settings.database_url, settings.database_connect_timeout)
    with Session(engine) as session:
        user = session.query(User).filter_by(username=args.username).first()
        if user is None:
            raise SystemExit(f"用户不存在：{args.username}")
        user.password_hash = hash_password(args.password)
        user.updated_at = utcnow()
        session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
        session.commit()
        print(f"已重置密码并注销该用户全部会话：{args.username}")
    engine.dispose()
    return 0


def create_admin(args: argparse.Namespace) -> int:
    settings = get_settings()
    if len(args.password) < settings.password_min_length:
        raise SystemExit(f"密码至少 {settings.password_min_length} 位。")
    engine = build_engine(settings.database_url, settings.database_connect_timeout)
    with Session(engine) as session:
        existing = session.query(User).filter_by(username=args.username).first()
        if existing:
            raise SystemExit(f"用户已存在：{args.username}")
        session.add(
            User(
                id=ulid(),
                username=args.username,
                display_name=args.username,
                password_hash=hash_password(args.password),
                role="admin",
            )
        )
        session.commit()
    engine.dispose()
    print(f"管理员已创建：{args.username}")
    return 0


# --------------------------------------------------------------------------- #
# copy-data (SQLite -> configured database, normally MySQL)
# --------------------------------------------------------------------------- #
def _copy_source_url(args: argparse.Namespace) -> str:
    if args.source_url:
        return args.source_url
    source = (
        Path(args.source).resolve()
        if args.source
        else get_settings().legacy_auth_db_path
    )
    if not source.exists():
        raise SystemExit(f"源数据库不存在：{source}")
    return url_for(source)


def copy_data(args: argparse.Namespace) -> int:
    """Copy an already-migrated SQLite database into the configured target."""
    from sqlalchemy import delete, func, inspect as sa_inspect, select

    settings = get_settings()
    source_url = _copy_source_url(args)
    target_url = args.target_url or settings.database_url
    if source_url == target_url:
        raise SystemExit("源库与目标库相同，无需复制。")

    source_engine = build_engine(source_url)
    target_engine = build_engine(target_url, settings.database_connect_timeout)

    source_tables = set(sa_inspect(source_engine).get_table_names())
    target_tables = set(sa_inspect(target_engine).get_table_names())

    if "alembic_version" not in source_tables:
        raise SystemExit(
            "源库不是当前结构（缺少 alembic_version）。请先用 migrate-legacy 迁移旧库。"
        )
    if "alembic_version" not in target_tables:
        raise SystemExit(
            "目标库尚未建表。请先执行：\n"
            "  backend\\.venv\\Scripts\\python.exe -m alembic -c backend/alembic.ini upgrade head"
        )

    print(f"源库   : {source_url}")
    print(f"目标库 : {target_url}")

    with source_engine.connect() as src, target_engine.connect() as dst:
        source_counts = {
            table.name: int(src.scalar(select(func.count()).select_from(table)) or 0)
            for table in (model.__table__ for model in COPY_ORDER)
            if table.name in source_tables
        }
        target_counts = {
            table.name: int(dst.scalar(select(func.count()).select_from(table)) or 0)
            for table in (model.__table__ for model in COPY_ORDER)
            if table.name in target_tables
        }

    non_empty = {name: count for name, count in target_counts.items() if count}

    if args.dry_run:
        print("dry-run：仅对比行数，不写入。")
        for model in COPY_ORDER:
            name = model.__table__.name
            if name not in source_counts:
                continue
            print(f"  {name:24s} 源 {source_counts[name]:6d} -> 目标 {target_counts.get(name, 0):6d}")
        source_engine.dispose()
        target_engine.dispose()
        return 0

    if non_empty and not args.force:
        raise SystemExit(
            f"目标库已有数据：{non_empty}\n确认清空目标库后重新复制请加 --force。"
        )

    if non_empty and args.force:
        with target_engine.begin() as dst:
            for model in reversed(COPY_ORDER):
                if model.__table__.name in target_tables:
                    dst.execute(delete(model.__table__))
        print("已清空目标库数据。")

    print("开始复制 ...")
    with source_engine.connect() as src, target_engine.begin() as dst:
        for model in COPY_ORDER:
            table = model.__table__
            if table.name not in source_tables:
                print(f"  {table.name}: 源库无此表，跳过")
                continue
            copied = 0
            batch: list[dict] = []
            result = src.execution_options(stream_results=True).execute(select(table))
            for row in result.mappings():
                batch.append(dict(row))
                if len(batch) >= 500:
                    dst.execute(table.insert(), batch)
                    copied += len(batch)
                    batch.clear()
            if batch:
                dst.execute(table.insert(), batch)
                copied += len(batch)
            print(f"  {table.name}: {copied}")

    print("校验行数 ...")
    ok = True
    with source_engine.connect() as src, target_engine.connect() as dst:
        for model in COPY_ORDER:
            table = model.__table__
            if table.name not in source_tables:
                continue
            source_count = int(src.scalar(select(func.count()).select_from(table)) or 0)
            target_count = int(dst.scalar(select(func.count()).select_from(table)) or 0)
            flag = "OK" if source_count == target_count else "DIFF"
            if source_count != target_count:
                ok = False
            print(f"  {table.name:24s} {source_count:6d} -> {target_count:6d}  [{flag}]")

    source_engine.dispose()
    target_engine.dispose()
    if not ok:
        raise SystemExit("行数校验不一致，请检查上面的 DIFF。")
    print("复制完成。")
    return 0


# --------------------------------------------------------------------------- #
# entrypoint
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m backend.app.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    copy_cmd = sub.add_parser("copy-data", help="把当前 SQLite 库的数据复制到 DATABASE_URL")
    copy_cmd.add_argument("--source", default=None, help="源 SQLite 文件（默认 LEGACY_AUTH_DB_PATH）")
    copy_cmd.add_argument("--source-url", default=None, help="源数据库 URL（优先于 --source）")
    copy_cmd.add_argument("--target-url", default=None, help="目标数据库 URL（默认 DATABASE_URL）")
    copy_cmd.add_argument("--force", action="store_true", help="目标库有数据时先清空再复制")
    copy_cmd.add_argument("--dry-run", action="store_true", help="只对比行数，不写入")
    copy_cmd.set_defaults(func=copy_data)

    migrate = sub.add_parser("migrate-legacy", help="构建新库并导入旧数据")
    migrate.add_argument("--source", default=None)
    migrate.add_argument("--target", default=None)
    migrate.add_argument("--knowledge-source", default=None)
    migrate.add_argument("--force", action="store_true", help="允许覆盖已存在的 target")
    migrate.add_argument("--replace", action="store_true", help="校验后替换正式数据库（自动备份）")
    migrate.set_defaults(func=migrate_legacy)

    verify = sub.add_parser("verify", help="对比新旧库行数")
    verify.add_argument("--source", required=True)
    verify.add_argument("--target", required=True)
    verify.add_argument("--knowledge-source", default=None)
    verify.set_defaults(
        func=lambda a: 0
        if verify_counts(
            Path(a.source).resolve(),
            Path(a.target).resolve(),
            Path(a.knowledge_source).resolve() if a.knowledge_source else None,
        )
        else 1
    )

    reconcile = sub.add_parser("reconcile-storage", help="登记旧模型/数据集文件")
    reconcile.set_defaults(func=reconcile_storage)

    admin = sub.add_parser("create-admin", help="创建管理员")
    admin.add_argument("--username", required=True)
    admin.add_argument("--password", required=True)
    admin.set_defaults(func=create_admin)

    reset = sub.add_parser("reset-password", help="重置用户密码并注销其会话")
    reset.add_argument("--username", required=True)
    reset.add_argument("--password", required=True)
    reset.set_defaults(func=reset_password)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
