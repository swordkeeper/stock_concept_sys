"""抓取同花顺全部概念下的全部股票（仅股票代码和名称），保存为一个 JSON 文件。

概念清单来自 backend/data/ths/ths_sectors.csv（由 fetch_ths_sectors.py 抓取）。
对每个概念：
1. 打开概念详情页 https://q.10jqka.com.cn/gn/detail/code/{概念代码}/，读取 clid（同花顺概念指数代码）；
2. 调用同花顺公开板块排行接口
   http://d.10jqka.com.cn/v2/blockrank/{指数代码}/8/d{数量}.js，
   一次获取该概念的全部成分股（字段 5=股票代码，55=股票名称）；
3. 仅保留股票代码和名称，写入 backend/data/ths/ths_concept_stocks.json。

用法（在 backend 目录下）:
    python scripts/fetch_ths_concept_stocks.py
    python scripts/fetch_ths_concept_stocks.py --concept 人工智能
    python scripts/fetch_ths_concept_stocks.py --limit-concepts 5 --no-save
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.data_sources.sector.ths_stocks import fetch_concept_stocks
from app.storage.file_store import FileStore

SOURCE_URL = "https://q.10jqka.com.cn/gn/"
OUTPUT_FILE = BACKEND_DIR / "data" / "ths" / "ths_concept_stocks.json"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def load_concepts(store: FileStore) -> list[dict[str, str]]:
    rows = store.load_sectors("ths")
    return [
        {"code": row["code"], "name": row["name"]}
        for row in rows
        if row["category"] == "concept"
    ]


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(tmp_path, path)


def build_summary(concepts: list[dict], entries: list[dict]) -> dict:
    incomplete = sum(1 for item in entries if not item["complete"])
    return {
        "source": "ths",
        "source_name": "同花顺",
        "source_url": SOURCE_URL,
        "updated_at": now_iso(),
        "concept_count": len(concepts),
        "finished_concept_count": len(entries),
        "complete_concept_count": len(entries) - incomplete,
        "incomplete_concept_count": incomplete,
        "total_stock_links": sum(item["stock_count"] for item in entries),
        "concepts": entries,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="抓取同花顺全部概念下的全部股票并保存为 JSON 文件")
    parser.add_argument("--concept", help="只抓取指定概念（概念名或概念代码）")
    parser.add_argument("--limit-concepts", type=int, default=None, help="只抓取前 N 个概念（调试用）")
    parser.add_argument("--timeout", type=float, default=15.0, help="单次请求超时秒数")
    parser.add_argument("--retries", type=int, default=5, help="单个请求失败重试次数")
    parser.add_argument("--workers", type=int, default=4, help="并发抓取线程数")
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE, help="输出 JSON 文件路径")
    parser.add_argument("--no-save", action="store_true", help="只抓取不写文件")
    parser.add_argument(
        "--retry-incomplete",
        action="store_true",
        help="读取已有输出文件，只重新抓取其中未完成的概念",
    )
    args = parser.parse_args()

    store = FileStore()
    all_concepts = load_concepts(store)
    concepts = all_concepts
    if args.concept:
        concepts = [
            item
            for item in all_concepts
            if item["name"] == args.concept or item["code"] == args.concept
        ]
        if not concepts:
            print(f"[FAIL] 未在概念清单中找到: {args.concept}", file=sys.stderr)
            return 1
    if args.limit_concepts is not None:
        concepts = concepts[: max(0, args.limit_concepts)]

    existing: dict[str, dict] = {}
    if args.retry_incomplete and args.output.exists():
        try:
            old_data = json.loads(args.output.read_text(encoding="utf-8"))
            existing = {
                item["code"]: item
                for item in old_data.get("concepts", [])
                if item.get("complete")
            }
        except Exception as exc:  # noqa: BLE001 - 旧文件损坏时按全新抓取处理
            print(f"[WARN] 读取已有输出失败，将重新抓取: {exc}", flush=True)

    slots: list[dict | None] = [
        existing.get(concept["code"]) if args.retry_incomplete else None
        for concept in concepts
    ]
    todo = [(idx, concept) for idx, concept in enumerate(concepts) if slots[idx] is None]
    todo_size = len(todo)
    started = time.perf_counter()
    workers = max(1, args.workers)
    print(f"开始抓取 {todo_size} 个概念（并发 {workers}，沿用已完成 {len(concepts) - todo_size} 个）...", flush=True)

    def run_one(index: int, concept: dict[str, str]) -> tuple[int, dict]:
        result = fetch_concept_stocks(
            concept["code"],
            concept["name"],
            timeout=args.timeout,
            retries=args.retries,
        )
        return index, result.to_dict()

    raw_done = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_one, idx, concept) for idx, concept in todo]
        for future in as_completed(futures):
            idx, entry = future.result()
            slots[idx] = entry
            raw_done += 1
            status = "完整" if entry["complete"] else f"未完成（{entry['error']}）"
            print(
                f"[{raw_done}/{todo_size}] {entry['code']} {entry['name']}"
                f"（指数 {entry['index_code'] or '-'}）：{status}，"
                f"股票 {entry['stock_count']}/{entry['total_count']} 只",
                flush=True,
            )
            if not args.no_save and (raw_done % 10 == 0 or raw_done == todo_size):
                entries = [item for item in slots if item is not None]
                save_json(args.output, build_summary(concepts, entries))

    entries = [item for item in slots if item is not None]
    summary = build_summary(concepts, entries)
    elapsed = time.perf_counter() - started
    print(
        f"[DONE] 概念 {summary['finished_concept_count']}/{len(concepts)} 个，"
        f"完整 {summary['complete_concept_count']} 个，未完成 {summary['incomplete_concept_count']} 个，"
        f"股票关系 {summary['total_stock_links']} 条，耗时 {elapsed:.1f}s",
        flush=True,
    )
    if not args.no_save:
        save_json(args.output, summary)
        print(f"[SAVED] {args.output}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
