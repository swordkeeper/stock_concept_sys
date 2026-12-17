"""开盘啦/开盘红概念板块获取并保存程序。

数据来源：开盘啦 App 公开 HTTP 接口（免费、无需登录、无需 Token）：
1. GetInterviewsByDateStock 获取全市场 A 股清单；
2. GetConceptJXBKw23 逐只查询个股所属概念/板块标签；
3. 反向聚合得到全部概念板块及成分股数量。

用法（在 backend 目录下）:
    python scripts/fetch_kaipanla_sectors.py
    python scripts/fetch_kaipanla_sectors.py --no-save
    python scripts/fetch_kaipanla_sectors.py --workers 16 --timeout 10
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

from app.data_sources.sector.kaipanla import KaipanlaSectorDataSource
from app.storage.file_store import FileStore


def main() -> int:
    parser = argparse.ArgumentParser(description="获取开盘啦/开盘红概念板块列表并保存到板块信息文件")
    parser.add_argument("--timeout", type=float, default=10.0, help="单次请求超时秒数")
    parser.add_argument("--retries", type=int, default=3, help="单个请求失败重试次数")
    parser.add_argument("--workers", type=int, default=16, help="并发查询个股的线程数")
    parser.add_argument("--trade-date", default=None, help="股票清单使用的交易日 YYYY-MM-DD")
    parser.add_argument("--no-save", action="store_true", help="只获取不保存")
    args = parser.parse_args()

    source = KaipanlaSectorDataSource(
        timeout=args.timeout,
        retries=args.retries,
        max_workers=args.workers,
        trade_date=args.trade_date,
    )
    store = FileStore()
    started = time.perf_counter()
    try:
        items = source.fetch_sectors()
    except Exception as exc:  # noqa: BLE001 - 测试/抓取脚本需要输出全部失败原因
        store.update_data_source(source.source_id, last_error=f"{type(exc).__name__}: {exc}")
        print(f"[FAIL] 开盘啦概念板块获取失败: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    elapsed = time.perf_counter() - started
    counts = Counter(item.category for item in items)
    summary = ", ".join(f"{key}={value}" for key, value in sorted(counts.items()))
    unique_count = len({item.code for item in items})
    total_links = sum(item.constituent_count or 0 for item in items)
    print(f"数据来源: {source.source_url}（开盘啦 App 个股 F10 概念题材接口）")
    print(
        f"[OK] 开盘啦概念板块获取成功: 共 {len(items)} 条（不重复 {unique_count} 条，{summary}），"
        f"成分股关系 {total_links} 条，耗时 {elapsed:.1f}s"
    )
    for item in items[:5]:
        print(f"  - [{item.category}] {item.code} {item.name} 成分股={item.constituent_count}")

    if args.no_save:
        print("已指定 --no-save，未写入数据库文件")
        return 0

    saved = store.save_sector_items(
        source_id=source.source_id,
        source_name=source.source_name,
        items=[item.to_dict() for item in items],
    )
    print(f"[SAVED] 板块信息 -> {store.sector_file(source.source_id)}（{saved} 条）")
    print(f"[SAVED] 数据源信息 -> {store.data_sources_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
