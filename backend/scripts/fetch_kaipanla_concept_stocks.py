"""抓取开盘啦/开盘红全部概念及全部 A 股的所属概念映射，保存为一个 JSON 文件。

数据来源：开盘啦 App 公开 HTTP 接口（免费、无需登录、无需 Token）：
1. GetInterviewsByDateStock：全市场 A 股清单（代码、名称）；
2. GetConceptJXBKw23：逐只查询个股所属概念/板块标签（CCode/CName）；
3. 反向聚合得到“概念 → 成分股”与“股票 → 所属概念”。

用法（在 backend 目录下）:
    python scripts/fetch_kaipanla_concept_stocks.py
    python scripts/fetch_kaipanla_concept_stocks.py --no-save
    python scripts/fetch_kaipanla_concept_stocks.py --workers 16 --timeout 10
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.data_sources.sector.kaipanla import fetch_kaipanla_concept_stock_mapping

OUTPUT_FILE = BACKEND_DIR / "data" / "kaipanla" / "kaipanla_concept_stocks.json"


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(tmp_path, path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="抓取开盘啦全部概念及全部 A 股的所属概念映射并保存为 JSON 文件"
    )
    parser.add_argument("--timeout", type=float, default=10.0, help="单次请求超时秒数")
    parser.add_argument("--retries", type=int, default=3, help="单个请求失败重试次数")
    parser.add_argument("--workers", type=int, default=16, help="并发查询个股的线程数")
    parser.add_argument("--trade-date", default=None, help="股票清单使用的交易日 YYYY-MM-DD")
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE, help="输出 JSON 文件路径")
    parser.add_argument("--no-save", action="store_true", help="只抓取不写文件")
    args = parser.parse_args()

    started = time.perf_counter()
    try:
        data = fetch_kaipanla_concept_stock_mapping(
            timeout=args.timeout,
            retries=args.retries,
            max_workers=args.workers,
            trade_date=args.trade_date,
        )
    except Exception as exc:  # noqa: BLE001 - 脚本需要输出完整失败原因
        print(f"[FAIL] 开盘啦概念成分股获取失败: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    elapsed = time.perf_counter() - started
    market_counts = data["market_stock_counts"]
    print(
        f"[OK] 开盘啦概念 {data['concept_count']} 个；"
        f"A 股 {data['stock_count']} 只（上证 {market_counts['sh']}、深证 {market_counts['sz']}、北证 {market_counts['bj']}），"
        f"其中有概念 {data['stock_with_concept_count']} 只；"
        f"概念-股票关系 {data['total_stock_links']} 条；"
        f"股票清单交易日 {data['trade_date']}；耗时 {elapsed:.1f}s"
    )
    for concept in data["concepts"][:5]:
        print(
            f"  - {concept['code']} {concept['name']} 成分股 {concept['stock_count']} 只"
            f"（{concept['stocks'][0]['code']} {concept['stocks'][0]['name']} ...）"
        )

    if args.no_save:
        print("已指定 --no-save，未写入文件")
        return 0

    save_json(args.output, data)
    print(f"[SAVED] {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
