"""初始化加餐 04 专用实验库：不碰日常 data/agent.db，默认复用已有数据。

用法（在仓库根目录）：
    python lectures/supplement-04-observability-trace-setup/samples/加餐04-最小复跑包-20261205/tools/init_experiment_db.py \
      --app case/customer-service-ticket-system/app/single-agent \
      --db case/customer-service-ticket-system/app/single-agent/data/jiacan04-experiment.db

行为：
- 目标库文件名必须包含 `jiacan04-experiment`，防止误指向日常库；
- 目标库不存在或 0 字节：从共享 test-data 导入订单/物流/知识库；
- 目标库三表都有数据且可读：直接复用，不执行 DELETE；
- 缺表、只部分有数据、读取异常（锁定/损坏）：停止；确认重建才加 --force，
  且先改名备份；
- 任何读取异常都不允许被当成“空表”继续导入。
"""
from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import sys
import uuid
from datetime import datetime
from pathlib import Path

TABLES = ("orders", "logistics", "knowledge")


def _inspect_db(db_path: Path) -> tuple[dict[str, int], set[str], str | None]:
    """返回各表计数、实际表集合、读取错误；读取失败不能当空库。"""
    counts: dict[str, int] = {}
    try:
        conn = sqlite3.connect(str(db_path))
        try:
            actual = {
                str(row[0])
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            for table in TABLES:
                if table not in actual:
                    counts[table] = 0
                    continue
                try:
                    row = conn.execute(f"SELECT count(*) FROM {table}").fetchone()
                    counts[table] = int(row[0]) if row else 0
                except sqlite3.Error as exc:
                    return {}, set(), f"{table}: {exc}"
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return {}, set(), str(exc)
    return counts, actual, None


def _backup(db_path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    backup = db_path.with_name(f"{db_path.name}.bak-{stamp}-{uuid.uuid4().hex[:8]}")
    while backup.exists():
        backup = db_path.with_name(
            f"{db_path.name}.bak-{stamp}-{uuid.uuid4().hex[:8]}"
        )
    shutil.move(str(db_path), str(backup))
    return backup


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化加餐 04 专用实验库")
    parser.add_argument("--app", required=True, help="阶段一应用目录（含 src/）")
    parser.add_argument("--db", required=True, help="实验库绝对路径或相对当前目录")
    parser.add_argument("--force", action="store_true", help="重建已有实验库（先备份）")
    args = parser.parse_args()

    app = Path(args.app).resolve()
    db_path = Path(args.db).resolve()
    if not (app / "src" / "models" / "database.py").is_file():
        print(f"应用目录不正确：{app}")
        return 2
    if "jiacan04-experiment" not in db_path.name:
        print(
            "拒绝初始化：实验库文件名必须包含 jiacan04-experiment，"
            "不能用日常 data/agent.db 或其它共享库。"
        )
        return 2

    if db_path.exists() and db_path.stat().st_size > 0:
        counts, actual, error = _inspect_db(db_path)
        if error:
            print(
                f"拒绝初始化：读取实验库失败（{error}）。"
                "数据库可能被锁定或损坏，不能当成空库导入。"
            )
            return 2
        missing = [table for table in TABLES if table not in actual]
        nonempty = [table for table in TABLES if counts.get(table, 0) > 0]
        if missing and not args.force:
            print(
                f"实验库缺表 {missing}，已停止；确认重建请加 --force（会先备份）。"
            )
            return 2
        if nonempty and len(nonempty) != len(TABLES) and not args.force:
            print(
                f"实验库不完整：{db_path} 仅 {nonempty} 有数据。"
                "先核查库来源；确认要重建请加 --force（会先备份）。"
            )
            return 2
        if len(nonempty) == len(TABLES) and not args.force:
            print(f"复用已有实验库：{db_path}（如要重建请加 --force）")
            return 0

    sys.path.insert(0, str(app))
    from src.models.database import Database, load_seeds  # noqa: E402

    case_root = app.parents[1]
    data_dir = case_root / "testing" / "test-data"
    required = [
        data_dir / "orders.json",
        data_dir / "logistics.json",
        data_dir / "knowledge-base",
    ]
    missing = [path for path in required if not path.exists()]
    if missing:
        print(f"种子数据不完整，拒绝初始化：缺失 {missing}")
        return 2
    try:
        orders, logistics, knowledge = load_seeds(data_dir)
    except (FileNotFoundError, ValueError) as exc:
        print(f"读取种子失败，拒绝初始化：{exc}")
        return 2
    expected = {
        "orders": len(orders), "logistics": len(logistics),
        "knowledge": len(knowledge),
    }
    if not all(expected.values()):
        print(f"种子数据为空，拒绝初始化：{expected}")
        return 2
    # 先在唯一临时库完成导入与计数校验；成功后才替换正式路径。
    temp_path = db_path.with_name(
        f".{db_path.name}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    )
    try:
        db = Database(temp_path)
        try:
            db.seed_loads(orders, logistics, knowledge)
            counts = db.table_counts()
        finally:
            db.close()
        if counts != expected:
            print(f"临时库表数量不符：期望 {expected}，实际 {counts}")
            return 2
        # 默认模式不替换任何已存在的库（包括并发创建的库）；--force 才备份。
        if db_path.exists():
            if args.force:
                backup = _backup(db_path)
                print(f"旧实验库已备份：{backup}")
            else:
                print(f"目标路径已存在（含并发创建或 0 字节文件），默认模式禁止替换：{db_path}")
                return 2
        try:
            os.link(temp_path, db_path)
        except FileExistsError:
            print(f"目标库在安装时被并发创建，保留原库并停止：{db_path}")
            return 2
    finally:
        for suffix in ("", "-wal", "-shm", "-journal"):
            path = Path(str(temp_path) + suffix)
            if path.exists():
                path.unlink()
    print(f"实验库初始化完成：{db_path} {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
