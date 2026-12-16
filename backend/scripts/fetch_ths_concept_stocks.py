"""抓取同花顺全部概念下的全部股票（仅股票代码和名称），保存为一个 JSON 文件。

概念清单来自 backend/data/sectors.csv（由 fetch_ths_sectors.py 抓取）。
逐个打开每个概念在 https://q.10jqka.com.cn/gn/ 首页对应的详情链接并翻页，
把每个概念下的所有股票代码、名称写入 backend/data/concept_stocks.json。

用法（在 backend 目录下）:
    python scripts/fetch_ths_concept_stocks.py
    python scripts/fetch_ths_concept_stocks.py --concept 人工智能
    python scripts/fetch_ths_concept_stocks.py --concept 302035 --max-pages 1 --no-save
    python scripts/fetch_ths_concept_stocks.py --limit-concepts 5 --no-save

同花顺匿名访问每个概念只开放前 5 页（50 只股票），第 6 页起会跳转登录页；
可先在浏览器登录同花顺后，把 Cookie 放进环境变量 THS_COOKIE 再运行本脚本。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.data_sources.sector.ths_stocks import fetch_concept_stocks
from app.storage.file_store import FileStore

SOURCE_URL = "https://q.10jqka.com.cn/gn/"
OUTPUT_FILE = BACKEND_DIR / "data" / "concept_stocks.json"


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


def main() -> int:
    parser = argparse.ArgumentParser(description="抓取同花顺全部概念下的全部股票并保存为 JSON 文件")
    parser.add_argument("--concept", help="只抓取指定概念（概念名或概念代码）")
    parser.add_argument("--limit-concepts", type=int, default=None, help="只抓取前 N 个概念（调试用）")
    parser.add_argument("--max-pages", type=int, default=None, help="每个概念最多抓取 N 页（调试用）")
    parser.add_argument("--timeout", type=float, default=15.0, help="单次请求超时秒数")
    parser.add_argument("--interval", type=float, default=0.15, help="翻页间隔秒数")
    parser.add_argument("--cookie", default=None, help="同花顺登录 Cookie（默认读环境变量 THS_COOKIE）")
    parser.add_argument("--output", type=Path, default=OUTPUT_FILE, help="输出 JSON 文件路径")
    parser.add_argument("--no-save", action="store_true", help="只抓取不写文件")
    args = parser.parse_args()

    store = FileStore()
    concepts = load_concepts(store)
    if args.concept:
        concepts = [
            item
            for item in concepts
            if item["name"] == args.concept or item["code"] == args.concept
        ]
        if not concepts:
            print(f"[FAIL] 未在概念清单中找到: {args.concept}", file=sys.stderr)
            return 1
    if args.limit_concepts is not None:
        concepts = concepts[: max(0, args.limit_concepts)]

    result: dict = {
        "source": "ths",
        "source_name": "同花顺",
        "source_url": SOURCE_URL,
        "updated_at": now_iso(),
        "concept_count": len(concepts),
        "concepts": [],
    }

    started = time.perf_counter()
    incomplete = 0
    for index, concept in enumerate(concepts, start=1):
        code, name = concept["code"], concept["name"]
        print(f"[{index}/{len(concepts)}] {code} {name} ...", flush=True)

        def report(page: int, total: int, count: int, _code: str = code) -> None:
            if page == 1 or page == total or page % 10 == 0:
                print(f"    {_code} 第 {page}/{total} 页，已获取 {count} 只", flush=True)

        item = fetch_concept_stocks(
            code,
            name,
            timeout=args.timeout,
            interval=args.interval,
            cookie=args.cookie,
            max_pages=args.max_pages,
            progress=report,
        )
        entry = item.to_dict()
        result["concepts"].append(entry)
        status = "完整" if entry["complete"] else f"未完成（{entry['error']}）"
        if not entry["complete"]:
            incomplete += 1
        print(
            f"    -> {status}：{entry['fetched_pages']}/{entry['total_pages']} 页，"
            f"{entry['stock_count']} 只股票",
            flush=True,
        )
        result["updated_at"] = now_iso()
        result["incomplete_concept_count"] = incomplete
        result["total_stock_links"] = sum(len(item["stocks"]) for item in result["concepts"])
        if not args.no_save:
            save_json(args.output, result)

    elapsed = time.perf_counter() - started
    total_links = sum(len(item["stocks"]) for item in result["concepts"])
    print(
        f"[DONE] 概念 {len(result['concepts'])} 个，股票关系 {total_links} 条，"
        f"未完成概念 {incomplete} 个，耗时 {elapsed:.1f}s"
    )
    if not args.no_save:
        print(f"[SAVED] {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
