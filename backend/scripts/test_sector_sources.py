"""板块数据源获取测试程序。

依次测试三个板块数据源能否获取数据：
    1. 同花顺（ths）
    2. 通达信（tdx，预留）
    3. 开盘啦/开盘红（kaipanla，预留）

用法（在 backend 目录下）:
    python scripts/test_sector_sources.py
    python scripts/test_sector_sources.py --source ths
    python scripts/test_sector_sources.py --save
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

from app.data_sources.sector import get_sector_sources
from app.storage.file_store import FileStore


def main() -> int:
    parser = argparse.ArgumentParser(description="测试同花顺、通达信、开盘啦/开盘红三个板块数据源")
    parser.add_argument(
        "--source",
        choices=["all", "ths", "tdx", "kaipanla"],
        default="all",
        help="要测试的数据源，默认全部测试",
    )
    parser.add_argument("--save", action="store_true", help="将获取成功的数据保存到板块信息文件")
    parser.add_argument("--timeout", type=float, default=15.0, help="单次请求超时秒数")
    parser.add_argument("--interval", type=float, default=0.3, help="翻页间隔秒数")
    args = parser.parse_args()

    sources = get_sector_sources()
    selected = list(sources) if args.source == "all" else [args.source]
    store = FileStore()
    results: list[tuple[str, str, str]] = []

    print("=== 板块数据源获取测试 ===")
    for source_id in selected:
        source = sources[source_id]
        print(f"\n[{source_id}] {source.source_name}")
        started = time.perf_counter()
        try:
            if source_id == "ths":
                source.timeout = args.timeout
                source.page_interval = args.interval
            items = source.fetch_sectors()
        except NotImplementedError as exc:
            print(f"  状态: 预留（未实现）- {exc}")
            results.append((source_id, source.source_name, "预留（未实现）"))
            continue
        except Exception as exc:  # noqa: BLE001 - 测试程序需要捕获并展示各类失败
            print(f"  状态: 失败 - {type(exc).__name__}: {exc}")
            results.append((source_id, source.source_name, f"失败：{type(exc).__name__}"))
            if args.save:
                store.update_data_source(source_id, last_error=f"{type(exc).__name__}: {exc}")
            continue

        elapsed = time.perf_counter() - started
        counts = Counter(item.category for item in items)
        summary = ", ".join(f"{key}={value}" for key, value in sorted(counts.items()))
        print(f"  状态: 成功 - 共 {len(items)} 条（{summary}），耗时 {elapsed:.1f}s")
        for item in items[:3]:
            print(
                f"  样例: [{item.category}] {item.code} {item.name} "
                f"涨跌幅={item.change_percent} 领涨股={item.lead_stock_name}"
            )
        results.append((source_id, source.source_name, f"成功：{len(items)} 条"))

        if args.save:
            entry = store.save_sector_items(
                source_id=source.source_id,
                source_name=source.source_name,
                items=[item.to_dict() for item in items],
                meta={"counts_by_category": dict(sorted(counts.items()))},
            )
            print(f"  已保存到 {store.sectors_file}（{entry['count']} 条）")

    print("\n=== 测试结果汇总 ===")
    for source_id, source_name, status in results:
        print(f"  {source_id:<9} {source_name:<10} {status}")

    has_failure = any(status.startswith("失败") for _, _, status in results)
    return 1 if has_failure else 0


if __name__ == "__main__":
    raise SystemExit(main())
