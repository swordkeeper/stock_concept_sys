from __future__ import annotations

import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

DATA_SOURCE_FIELDS = [
    "id", "name", "category", "position", "status", "source_url",
    "description", "last_fetched_at", "last_count", "last_error",
]
STOCK_FIELDS = ["symbol", "name", "market", "source", "updated_at"]
SECTOR_FIELDS = [
    "source", "source_name", "category", "code", "name", "change_percent",
    "total_volume", "total_amount", "net_inflow", "up_count", "down_count",
    "avg_price", "constituent_count", "lead_stock_name", "lead_stock_symbol",
    "lead_stock_price", "lead_stock_change_percent", "extras", "fetched_at",
]
# 板块数据按数据源分目录、分文件保存：data/{source_id}/{source_id}_sectors.csv
# 例如 data/ths/ths_sectors.csv、data/tdx/tdx_sectors.csv、data/kaipanla/kaipanla_sectors.csv
SECTOR_FILE_TEMPLATE = "{source_id}_sectors.csv"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class FileStore:
    """文件型数据库：用三个 CSV 文件保存数据源信息、个股信息、板块信息。"""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data_sources_file = self.data_dir / "data_sources.csv"
        self.stocks_file = self.data_dir / "stocks.csv"
        self._ensure_file(self.data_sources_file, DATA_SOURCE_FIELDS)
        self._ensure_file(self.stocks_file, STOCK_FIELDS)

    def sector_file(self, source_id: str) -> Path:
        """返回指定数据源的板块数据文件路径（data/{source_id}/{source_id}_sectors.csv）。"""
        return self.data_dir / source_id / SECTOR_FILE_TEMPLATE.format(source_id=source_id)

    def _ensure_file(self, path: Path, fields: list[str]) -> None:
        if not path.exists():
            self._write_rows(path, fields, [])

    def _read_rows(self, path: Path, fields: list[str]) -> list[dict[str, str]]:
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            return [{field: (row.get(field) or "") for field in fields} for row in reader]

    def _write_rows(self, path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(tmp_path, path)

    def load_data_sources(self) -> list[dict[str, str]]:
        return self._read_rows(self.data_sources_file, DATA_SOURCE_FIELDS)

    def update_data_source(self, source_id: str, **fields: Any) -> None:
        rows = self.load_data_sources()
        clean = {key: ("" if value is None else str(value)) for key, value in fields.items()}
        for row in rows:
            if row.get("id") == source_id:
                row.update(clean)
                break
        else:
            rows.append({"id": source_id, **clean})
        self._write_rows(self.data_sources_file, DATA_SOURCE_FIELDS, rows)

    def load_stocks(self) -> list[dict[str, str]]:
        return self._read_rows(self.stocks_file, STOCK_FIELDS)

    def load_sectors(self, source_id: str | None = None) -> list[dict[str, str]]:
        if source_id is not None:
            return self._read_rows(self.sector_file(source_id), SECTOR_FIELDS)
        rows: list[dict[str, str]] = []
        for path in sorted(self.data_dir.glob("*/*_sectors.csv")):
            rows.extend(self._read_rows(path, SECTOR_FIELDS))
        return rows

    def save_sector_items(
        self,
        source_id: str,
        source_name: str,
        items: list[dict[str, Any]],
    ) -> int:
        """覆盖写入某数据源的板块数据文件（{source_id}/{source_id}_sectors.csv），并回写数据源信息。"""
        timestamp = now_iso()
        rows: list[dict[str, Any]] = []
        for item in items:
            extras = item.get("extra") or {}
            row = {
                "source": source_id,
                "source_name": source_name,
                "category": item.get("category"),
                "code": item.get("code"),
                "name": item.get("name"),
                "change_percent": item.get("change_percent"),
                "total_volume": item.get("total_volume"),
                "total_amount": item.get("total_amount"),
                "net_inflow": item.get("net_inflow"),
                "up_count": item.get("up_count"),
                "down_count": item.get("down_count"),
                "avg_price": item.get("avg_price"),
                "constituent_count": item.get("constituent_count"),
                "lead_stock_name": item.get("lead_stock_name"),
                "lead_stock_symbol": item.get("lead_stock_symbol"),
                "lead_stock_price": item.get("lead_stock_price"),
                "lead_stock_change_percent": item.get("lead_stock_change_percent"),
                "extras": json.dumps(extras, ensure_ascii=False) if extras else "",
                "fetched_at": timestamp,
            }
            rows.append({key: ("" if value is None else value) for key, value in row.items()})
        self._write_rows(self.sector_file(source_id), SECTOR_FIELDS, rows)
        self.update_data_source(
            source_id,
            status="enabled",
            last_fetched_at=timestamp,
            last_count=len(items),
            last_error=None,
        )
        return len(items)
