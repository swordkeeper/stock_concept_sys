"""同花顺板块数据获取并保存程序。

数据来源网页: https://q.10jqka.com.cn/gn/

用法（在 backend 目录下）:
    python scripts/fetch_ths_sectors.py
    python scripts/fetch_ths_sectors.py --no-save
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.data_sources.sector.ths import ThsSectorDataSource
from app.storage.file_store import FileStore


def main() -> int:
    parser = argparse.ArgumentParser(description="获取同花顺板块（行业/概念）数据并保存到板块信息文件")
    parser.add_argument("--timeout", type=float, default=15.0, help="单次请求超时秒数")
    parser.add_argument("--interval", type=float, default=0.3, help="翻页间隔秒数")
    parser.add_argument("--no-save", action="store_true", help="只获取不保存")
    args = parser.parse_args()

    source = ThsSectorDataSource(timeout=args.timeout, page_interval=args.interval)
    store = FileStore()
    started = time.perf_counter()
    try:
        items = source.fetch_sectors()
    except Exception as exc:  # noqa: BLE001 - 测试/抓取脚本需要输出全部失败原因
        store.update_data_source(source.source_id, last_error=f"{type(exc).__name__}: {exc}")
        print(f"[FAIL] 同花顺板块获取失败: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    elapsed = time.perf_counter() - started
    counts = Counter(item.category for item in items)
    summary = ", ".join(f"{key}={value}" for key, value in sorted(counts.items()))
    unique_count = len({item.code for item in items})
    print(f"数据来源网页: {source.source_url}")
    print(
        f"[OK] 同花顺板块获取成功: 共 {len(items)} 条（不重复 {unique_count} 条，{summary}），"
        f"耗时 {elapsed:.1f}s"
    )
    for item in items[:5]:
        print(
            f"  - [{item.category}] {item.code} {item.name} "
            f"涨跌幅={item.change_percent} 领涨股={item.lead_stock_name}"
        )

    if args.no_save:
        print("已指定 --no-save，未写入数据库文件")
        return 0

    saved = store.save_sector_items(
        source_id=source.source_id,
        source_name=source.source_name,
        items=[item.to_dict() for item in items],
    )
    print(f"[SAVED] 板块信息 -> {store.sectors_file}（{saved} 条）")
    print(f"[SAVED] 数据源信息 -> {store.data_sources_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
