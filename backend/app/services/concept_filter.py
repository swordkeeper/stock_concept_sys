"""按数据源筛选规则文件清洗概念数据（同花顺 / 通达信 / 开盘啦通用）。

每个数据源对应一个子目录 ``backend/data/{source}/``，其中包含规则文件
``{source}_filters.json``、主数据文件 ``{source}_sectors.csv`` / ``{source}_concept_stocks.json``
以及被删文件 ``{source}_sectors_removed.csv`` / ``{source}_concept_stocks_removed.json``。
规则文件结构为::

    {
      "source": "kaipanla",
      "source_name": "开盘啦/开盘红",
      "rules": [
        {
          "id": "region",
          "enabled": true,
          "description": "删除地域类概念",
          "match": {
            "codes": ["801457", ...],
            "names": ["武汉", ...],
            "name_contains": ["自贸区"],
            "name_regex": ["^.*概念$"]
          }
        }
      ]
    }

匹配语义：
- 只执行 ``enabled`` 不为 false 且 ``match`` 非空的规则；
- 同一条规则内 ``codes`` / ``names`` / ``name_contains`` / ``name_regex`` 任意一项命中即匹配（OR）；
- 多条规则之间任意一条命中即移除（OR）；
- 命中概念后：
  1. 从 ``{source}_sectors.csv`` 删除对应行；
  2. 从 ``{source}_concept_stocks.json`` 的 ``concepts`` 删除对应概念；
  3. 若映射文件含反向 ``stocks``，从每只股票的 ``concepts`` 中移除对应概念并重算 ``concept_count``；
  4. 被删除的概念与受影响的股票**不会真正丢失**，而是合并保存到
     ``{source}_sectors_removed.csv`` 与 ``{source}_concept_stocks_removed.json``；
  5. 重算映射文件中的概念数、关系数等统计字段，并更新 ``data_sources.csv`` 的 ``last_count``。
"""

from __future__ import annotations

import csv
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from app.storage.file_store import DATA_DIR, SECTOR_FIELDS, FileStore

SOURCE_NAMES: dict[str, str] = {
    "ths": "同花顺",
    "tdx": "通达信",
    "kaipanla": "开盘啦/开盘红",
}

A_SHARE_PREFIXES: dict[str, tuple[str, ...]] = {
    "sz": ("000", "001", "002", "003", "300", "301", "302"),
    "sh": ("600", "601", "603", "605", "688", "689"),
    "bj": ("920",),
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def infer_market(code: str) -> str:
    for market, prefixes in A_SHARE_PREFIXES.items():
        if code.startswith(prefixes):
            return market
    return ""


def filters_file(source_id: str, data_dir: Path = DATA_DIR) -> Path:
    return Path(data_dir) / source_id / f"{source_id}_filters.json"


def sectors_file(source_id: str, data_dir: Path = DATA_DIR) -> Path:
    return Path(data_dir) / source_id / f"{source_id}_sectors.csv"


def mapping_file(source_id: str, data_dir: Path = DATA_DIR) -> Path:
    return Path(data_dir) / source_id / f"{source_id}_concept_stocks.json"


def removed_sectors_file(source_id: str, data_dir: Path = DATA_DIR) -> Path:
    return Path(data_dir) / source_id / f"{source_id}_sectors_removed.csv"


def removed_mapping_file(source_id: str, data_dir: Path = DATA_DIR) -> Path:
    return Path(data_dir) / source_id / f"{source_id}_concept_stocks_removed.json"


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


def load_filter_config(source_id: str, data_dir: Path = DATA_DIR) -> dict[str, Any]:
    path = filters_file(source_id, data_dir)
    if not path.exists():
        raise FileNotFoundError(f"找不到筛选规则文件: {path}")
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"筛选规则文件格式错误（应为 JSON 对象）: {path}")
    rules = config.get("rules") or []
    if not isinstance(rules, list):
        raise ValueError(f"筛选规则文件 rules 应为数组: {path}")
    config["rules"] = rules
    return config


def _compile_rule(rule: dict[str, Any], source_id: str) -> dict[str, Any]:
    match = rule.get("match") or {}
    if not isinstance(match, dict):
        raise ValueError(f"[{source_id}] 规则 {rule.get('id')} 的 match 应为对象")
    codes = set(_as_list(match.get("codes")))
    names = set(_as_list(match.get("names")))
    name_contains = [item.casefold() for item in _as_list(match.get("name_contains"))]
    name_regex = []
    for pattern in _as_list(match.get("name_regex")):
        try:
            name_regex.append(re.compile(pattern))
        except re.error as exc:
            raise ValueError(
                f"[{source_id}] 规则 {rule.get('id')} 的正则表达式无效: {pattern} ({exc})"
            ) from exc
    if not (codes or names or name_contains or name_regex):
        raise ValueError(f"[{source_id}] 规则 {rule.get('id')} 的 match 不能为空")
    return {
        "id": str(rule.get("id") or "unnamed"),
        "description": str(rule.get("description") or ""),
        "codes": codes,
        "names": names,
        "name_contains": name_contains,
        "name_regex": name_regex,
    }


def compile_rules(source_id: str, rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    compiled: list[dict[str, Any]] = []
    for rule in rules:
        if not isinstance(rule, dict):
            continue
        if rule.get("enabled", True) is False:
            continue
        compiled.append(_compile_rule(rule, source_id))
    return compiled


def concept_matches(concept: dict[str, Any], compiled_rule: dict[str, Any]) -> bool:
    code = str(concept.get("code") or "").strip()
    name = str(concept.get("name") or "").strip()
    if code in compiled_rule["codes"] or name in compiled_rule["names"]:
        return True
    lowered = name.casefold()
    if any(keyword in lowered for keyword in compiled_rule["name_contains"]):
        return True
    return any(pattern.search(name) for pattern in compiled_rule["name_regex"])


def select_excluded(
    concepts: list[dict[str, Any]], compiled_rules: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]]]:
    """按规则拆分概念，返回 (保留概念, 被移除概念, 本次命中的规则摘要)。"""
    kept: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    matched_rules: dict[str, dict[str, str]] = {}
    for concept in concepts:
        matched = None
        for rule in compiled_rules:
            if concept_matches(concept, rule):
                matched = rule
                break
        if matched is None:
            kept.append(concept)
            continue
        excluded.append(concept)
        matched_rules.setdefault(
            matched["id"], {"id": matched["id"], "description": matched["description"]}
        )
    return kept, excluded, list(matched_rules.values())


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return [{field: (row.get(field) or "") for field in SECTOR_FIELDS} for row in reader]


def write_csv_rows(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=SECTOR_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp_path, path)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(tmp_path, path)


def _concept_stock_count(concept: dict[str, Any]) -> int:
    if isinstance(concept.get("stock_count"), int):
        return concept["stock_count"]
    if isinstance(concept.get("total_count"), int):
        return concept["total_count"]
    return len(concept.get("stocks") or [])


def _build_removed_stocks(removed_concepts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    stocks: dict[str, dict[str, Any]] = {}
    for concept in removed_concepts:
        concept_name = str(concept.get("name") or "")
        for item in concept.get("stocks") or []:
            code = str(item.get("code") or "").strip()
            if not code:
                continue
            entry = stocks.get(code)
            if entry is None:
                entry = {
                    "code": code,
                    "name": str(item.get("name") or "").strip(),
                    "market": str(item.get("market") or infer_market(code)),
                    "removed_concept_count": 0,
                    "concepts": [],
                }
                stocks[code] = entry
            if concept_name and concept_name not in entry["concepts"]:
                entry["concepts"].append(concept_name)
                entry["removed_concept_count"] += 1
    return list(stocks.values())


def apply_filters_to_source(
    source_id: str,
    *,
    data_dir: Path = DATA_DIR,
    dry_run: bool = False,
) -> dict[str, Any]:
    """对单个数据源执行规则文件中的筛选条件，返回本次执行统计。"""
    if source_id not in SOURCE_NAMES:
        raise ValueError(f"不支持的数据源: {source_id}")

    config = load_filter_config(source_id, data_dir)
    compiled_rules = compile_rules(source_id, config.get("rules") or [])
    base_result: dict[str, Any] = {
        "source": source_id,
        "source_name": SOURCE_NAMES[source_id],
        "rules_file": str(filters_file(source_id, data_dir)),
        "enabled_rule_count": len(compiled_rules),
    }
    if not compiled_rules:
        base_result.update({"status": "no_rules", "removed_concept_count": 0, "removed_stock_link_count": 0})
        return base_result

    sectors_path = sectors_file(source_id, data_dir)
    mapping_path = mapping_file(source_id, data_dir)
    if not sectors_path.exists() or not mapping_path.exists():
        raise FileNotFoundError(
            f"找不到 {source_id} 的数据文件: {sectors_path} / {mapping_path}"
        )

    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    concepts: list[dict[str, Any]] = mapping.get("concepts") or []
    csv_rows = load_csv_rows(sectors_path)
    if {str(c.get("code")) for c in concepts} != {row["code"] for row in csv_rows}:
        raise ValueError(f"[{source_id}] CSV 与 JSON 的概念代码集合不一致，请先确认数据文件")

    kept_concepts, excluded_concepts, matched_rules = select_excluded(concepts, compiled_rules)
    if not excluded_concepts:
        base_result.update(
            {
                "status": "no_matches",
                "removed_concept_count": 0,
                "removed_stock_link_count": 0,
            }
        )
        return base_result

    excluded_codes = {str(c.get("code")) for c in excluded_concepts}
    excluded_names = {str(c.get("name")) for c in excluded_concepts}
    new_removed_rows = [row for row in csv_rows if row["code"] in excluded_codes]
    kept_rows = [row for row in csv_rows if row["code"] not in excluded_codes]
    new_removed_links = sum(_concept_stock_count(c) for c in excluded_concepts)

    base_result.update(
        {
            "status": "dry_run" if dry_run else "applied",
            "removed_concept_count": len(excluded_concepts),
            "removed_stock_link_count": new_removed_links,
            "removed_concepts": [
                {"code": c.get("code"), "name": c.get("name")} for c in excluded_concepts
            ],
            "matched_rules": matched_rules,
        }
    )
    if dry_run:
        return base_result

    # 合并历史被删除内容（多次添加规则时不会丢失之前移出的概念）
    existing_removed_concepts: list[dict[str, Any]] = []
    existing_removed_rows: list[dict[str, str]] = []
    removed_mapping_path = removed_mapping_file(source_id, data_dir)
    removed_sectors_path = removed_sectors_file(source_id, data_dir)
    if removed_mapping_path.exists():
        try:
            existing_removed_concepts = (
                json.loads(removed_mapping_path.read_text(encoding="utf-8")).get("concepts") or []
            )
        except Exception:  # noqa: BLE001 - 旧文件损坏时以本次移除内容为准
            existing_removed_concepts = []
    if removed_sectors_path.exists():
        try:
            existing_removed_rows = load_csv_rows(removed_sectors_path)
        except Exception:  # noqa: BLE001
            existing_removed_rows = []

    merged_removed_concepts = list(existing_removed_concepts)
    existing_removed_codes = {str(c.get("code")) for c in merged_removed_concepts}
    for concept in excluded_concepts:
        if str(concept.get("code")) not in existing_removed_codes:
            merged_removed_concepts.append(concept)
    merged_removed_rows = list(existing_removed_rows)
    existing_row_codes = {row["code"] for row in merged_removed_rows}
    for row in new_removed_rows:
        if row["code"] not in existing_row_codes:
            merged_removed_rows.append(row)

    removed_stocks = _build_removed_stocks(merged_removed_concepts)
    total_removed_links = sum(_concept_stock_count(c) for c in merged_removed_concepts)
    timestamp = now_iso()

    removed_payload = {
        "source": mapping.get("source") or source_id,
        "source_name": mapping.get("source_name") or SOURCE_NAMES[source_id],
        "source_url": mapping.get("source_url") or "",
        "trade_date": mapping.get("trade_date"),
        "removed_reason": "filter_rules",
        "removed_reason_desc": "按筛选规则文件移出的概念",
        "rules": matched_rules,
        "updated_at": timestamp,
        "removed_concept_count": len(merged_removed_concepts),
        "removed_stock_link_count": total_removed_links,
        "affected_stock_count": len(removed_stocks),
        "concepts": merged_removed_concepts,
        "stocks": removed_stocks,
    }

    # 清理主映射中的反向股票概念列表
    cleaned_stocks: list[dict[str, Any]] | None = None
    if isinstance(mapping.get("stocks"), list):
        cleaned_stocks = []
        for stock in mapping["stocks"]:
            old_concepts = stock.get("concepts") or []
            remaining = [name for name in old_concepts if name not in excluded_names]
            updated_stock = dict(stock)
            updated_stock["concepts"] = remaining
            updated_stock["concept_count"] = len(remaining)
            cleaned_stocks.append(updated_stock)

    cleaned_mapping = dict(mapping)
    cleaned_mapping.pop("cleaning", None)
    cleaned_mapping["updated_at"] = timestamp
    cleaned_mapping["concept_count"] = len(kept_concepts)
    cleaned_mapping["total_stock_links"] = sum(
        _concept_stock_count(c) for c in kept_concepts
    )
    if cleaned_stocks is not None:
        cleaned_mapping["stocks"] = cleaned_stocks
        if "stock_count" in cleaned_mapping:
            cleaned_mapping["stock_count"] = len(cleaned_stocks)
        if "stock_with_concept_count" in cleaned_mapping:
            cleaned_mapping["stock_with_concept_count"] = sum(
                1 for stock in cleaned_stocks if stock["concept_count"] > 0
            )
        if "stock_without_concept_count" in cleaned_mapping:
            cleaned_mapping["stock_without_concept_count"] = sum(
                1 for stock in cleaned_stocks if stock["concept_count"] == 0
            )
    if "complete_concept_count" in cleaned_mapping:
        complete_count = sum(1 for c in kept_concepts if c.get("complete"))
        cleaned_mapping["complete_concept_count"] = complete_count
        cleaned_mapping["incomplete_concept_count"] = len(kept_concepts) - complete_count
        if "finished_concept_count" in cleaned_mapping:
            cleaned_mapping["finished_concept_count"] = complete_count
    cleaned_mapping["concepts"] = kept_concepts
    cleaned_mapping["filtering"] = {
        "updated_at": timestamp,
        "rules_file": filters_file(source_id, data_dir).name,
        "rules": matched_rules,
        "last_run_removed_concept_count": len(excluded_concepts),
        "last_run_removed_stock_link_count": new_removed_links,
        "total_removed_concept_count": len(merged_removed_concepts),
        "total_removed_stock_link_count": total_removed_links,
        "affected_stock_count": len(removed_stocks),
    }

    # 先写被删除文件，再覆盖主文件，避免中途失败导致数据丢失
    write_csv_rows(removed_sectors_path, merged_removed_rows)
    write_json(removed_mapping_path, removed_payload)
    write_csv_rows(sectors_path, kept_rows)
    write_json(mapping_path, cleaned_mapping)

    FileStore(data_dir=data_dir).update_data_source(source_id, last_count=len(kept_rows))

    base_result.update(
        {
            "remaining_concept_count": len(kept_concepts),
            "remaining_stock_link_count": cleaned_mapping["total_stock_links"],
            "total_removed_concept_count": len(merged_removed_concepts),
            "total_removed_stock_link_count": total_removed_links,
            "affected_stock_count": len(removed_stocks),
            "removed_sectors_file": str(removed_sectors_path),
            "removed_mapping_file": str(removed_mapping_path),
            "sectors_file": str(sectors_path),
            "mapping_file": str(mapping_path),
        }
    )
    return base_result
