"""初始化数据库并写入种子数据（分类知识库 + 常见物品分类库）。

用法：在项目根目录执行  python scripts/init_data.py
表已存在且已有数据时不会重复写入。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

from database import SessionLocal, init_db  # noqa: E402
from models import GarbageItem, Knowledge  # noqa: E402


def seed() -> None:
    init_db()

    with SessionLocal() as session:
        if session.query(Knowledge).count() == 0:
            knowledge = json.loads(
                (ROOT / "data" / "knowledge.json").read_text(encoding="utf-8")
            )
            for row in knowledge:
                session.add(Knowledge(**row))
            session.commit()
            print(f"已写入分类知识库 {len(knowledge)} 条。")
        else:
            print("知识库已有数据，跳过。")

        if session.query(GarbageItem).count() == 0:
            items = json.loads(
                (ROOT / "data" / "items.json").read_text(encoding="utf-8")
            )
            for row in items:
                session.add(GarbageItem(**row))
            session.commit()
            print(f"已写入常见物品分类 {len(items)} 条。")
        else:
            print("物品库已有数据，跳过。")


if __name__ == "__main__":
    seed()
