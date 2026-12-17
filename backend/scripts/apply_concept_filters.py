"""按数据源筛选规则文件执行概念筛选/清洗（同花顺 / 通达信 / 开盘啦通用）。

完整说明文档见：docs/CONCEPT_FILTER.md

规则文件位于 backend/data/{source}/（按数据源分子目录，文件名以数据源名开头）：
- data/ths/ths_filters.json          同花顺（初始 rules 为空）
- data/tdx/tdx_filters.json          通达信（初始 rules 为空）
- data/kaipanla/kaipanla_filters.json 开盘啦/开盘红（内置 region 规则）

规则文件结构::

    {
      "source": "kaipanla",
      "source_name": "开盘啦/开盘红",
      "rules": [
        {
          "id": "region",
          "enabled": true,
          "description": "删除地域类概念",
          "match": {
            "codes": ["801457", ...],          # 概念代码精确匹配
            "names": ["武汉", ...],            # 概念名称精确匹配
            "name_contains": ["自贸区"],        # 名称包含关键词（不区分大小写）
            "name_regex": ["^.*概念$"]          # 名称正则 re.search
          }
        }
      ]
    }

执行规则：
1. 只执行 enabled 不为 false 且 match 非空的规则；同一条规则内任意匹配字段命中即匹配（OR），
   多条规则之间任意一条命中即移除（OR）；
2. 规则文件为空或没有命中时不做任何修改（幂等）；
3. 命中的概念从 data/{source}/{source}_sectors.csv 删除对应行，并从
   data/{source}/{source}_concept_stocks.json 的 concepts 中删除；若映射含反向 stocks，
   同步从每只股票的 concepts 中移除并重算 concept_count；
4. 被移出的概念不是真正删除，而是合并保存到 data/{source}/{source}_sectors_removed.csv 与
   data/{source}/{source}_concept_stocks_removed.json（多次运行累计，不覆盖历史被删概念）；
5. 重算主映射文件的 concept_count / total_stock_links / stock_with_concept_count 等统计字段，
   写入 filtering 信息，并更新 data/data_sources.csv 中对应数据源的 last_count；
6. --dry-run 只输出命中概念与关系数，不写任何文件。

用法（在 backend 目录下）:
    python scripts/apply_concept_filters.py                 # 依次处理三个数据源
    python scripts/apply_concept_filters.py --source kaipanla
    python scripts/apply_concept_filters.py --source ths --dry-run
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.concept_filter import SOURCE_NAMES, apply_filters_to_source


def main() -> int:
    parser = argparse.ArgumentParser(description="按规则文件清洗指定数据源的概念数据")
    parser.add_argument(
        "--source",
        choices=["all", "ths", "tdx", "kaipanla"],
        default="all",
        help="要处理的数据源，默认 all（依次处理 ths、tdx、kaipanla）",
    )
    parser.add_argument("--dry-run", action="store_true", help="只检查命中情况，不写任何文件")
    args = parser.parse_args()

    sources = list(SOURCE_NAMES) if args.source == "all" else [args.source]
    failed = 0
    for source_id in sources:
        print(f"\n==== {source_id}（{SOURCE_NAMES[source_id]}）====")
        try:
            result = apply_filters_to_source(source_id, dry_run=args.dry_run)
        except Exception as exc:  # noqa: BLE001 - 命令行程序需要输出完整错误
            failed += 1
            print(f"[FAIL] {type(exc).__name__}: {exc}", file=sys.stderr)
            continue

        status = result["status"]
        if status == "no_rules":
            print(f"[SKIP] 规则文件 {result['rules_file']} 中没有启用的筛选规则，未做任何修改")
            continue
        if status == "no_matches":
            print(
                f"[SKIP] 规则文件 {result['rules_file']} 有 {result['enabled_rule_count']} 条规则，"
                "但当前数据没有匹配的概念，未做任何修改"
            )
            continue

        removed = result.get("removed_concepts") or []
        rule_ids = ", ".join(rule["id"] for rule in result.get("matched_rules") or [])
        print(
            f"[{'DRY-RUN' if status == 'dry_run' else 'OK'}] 命中规则 [{rule_ids}]："
            f"移除概念 {result['removed_concept_count']} 个、概念-股票关系 {result['removed_stock_link_count']} 条"
        )
        for concept in removed[:10]:
            print(f"  - {concept['code']} {concept['name']}")
        if len(removed) > 10:
            print(f"  ... 其余 {len(removed) - 10} 个见 *_removed 文件")

        if status == "dry_run":
            print("已指定 --dry-run，未写入任何文件")
            continue

        print(
            f"清洗后主文件: 概念 {result['remaining_concept_count']} 个、"
            f"概念-股票关系 {result['remaining_stock_link_count']} 条"
        )
        print(
            f"被删除文件累计: 概念 {result['total_removed_concept_count']} 个、"
            f"关系 {result['total_removed_stock_link_count']} 条、"
            f"受影响股票 {result['affected_stock_count']} 只"
        )
        print(f"  [SAVED] {result['sectors_file']}")
        print(f"  [SAVED] {result['mapping_file']}")
        print(f"  [SAVED] {result['removed_sectors_file']}")
        print(f"  [SAVED] {result['removed_mapping_file']}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
