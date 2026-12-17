"""抓取通达信全部概念及全部 A 股的所属概念映射，保存为一个 JSON 文件。

数据来源：通达信行情服务器 TCP 协议（默认端口 7709），无需登录：
1. block_gn.dat：全部概念板块及其成分股代码；
2. 证券列表接口：沪、深、北三个市场的证券代码与名称，按 A 股前缀筛选全部 A 股；
3. 将概念成分股代码与 A 股名单对齐，得到“概念 → 成分股”与“股票 → 所属概念”。

用法（在 backend 目录下）:
    python scripts/fetch_tdx_concept_stocks.py
    python scripts/fetch_tdx_concept_stocks.py --no-save
    python scripts/fetch_tdx_concept_stocks.py --timeout 8 --retries 4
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

from app.data_sources.sector.tdx_stocks import fetch_tdx_concept_stock_mapping

OUTPUT_FILE = BACKEND_DIR / "data" / "tdx" / "tdx_concept_stocks.json"


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(tmp_path, path)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="抓取通达信全部概念及全部 A 股的所属概念映射并保存为 JSON 文件"
    )
    parser.add_argument("--timeout", type=float, default=5.0, help="单次请求超时秒数")
    parser.add_argument("--retries", type=int, default=3, help="单个请求失败重试次数")
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE, help="输出 JSON 文件路径")
    parser.add_argument("--no-save", action="store_true", help="只抓取不写文件")
    args = parser.parse_args()

    started = time.perf_counter()
    try:
        data = fetch_tdx_concept_stock_mapping(timeout=args.timeout, retries=args.retries)
    except Exception as exc:  # noqa: BLE001 - 脚本需要输出完整失败原因
        print(f"[FAIL] 通达信概念成分股获取失败: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    elapsed = time.perf_counter() - started
    market_counts = data["market_stock_counts"]
    print(
        f"[OK] 通达信概念 {data['concept_count']} 个；"
        f"A 股 {data['stock_count']} 只（上证 {market_counts['sh']}、深证 {market_counts['sz']}、北证 {market_counts['bj']}），"
        f"其中有概念 {data['stock_with_concept_count']} 只；"
        f"概念-股票关系 {data['total_stock_links']} 条；"
        f"未匹配代码 {data['unmatched_code_count']} 个；耗时 {elapsed:.1f}s"
    )
    for concept in data["concepts"][:5]:
        print(
            f"  - {concept['code']} 成分股 {concept['stock_count']} 只"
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
