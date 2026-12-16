from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class FileStore:
    """文件型数据库：维护数据源信息、个股信息、板块信息三个 JSON 文件。"""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.data_sources_file = self.data_dir / "data_sources.json"
        self.stocks_file = self.data_dir / "stocks.json"
        self.sectors_file = self.data_dir / "sectors.json"
        self._ensure_files()

    def _ensure_files(self) -> None:
        defaults: dict[Path, dict[str, Any]] = {
            self.data_sources_file: {"updated_at": None, "items": []},
            self.stocks_file: {"updated_at": None, "items": []},
            self.sectors_file: {"updated_at": None, "sources": {}},
        }
        for path, default in defaults.items():
            if not path.exists():
                self._write(path, default)

    def _read(self, path: Path, default: dict[str, Any]) -> dict[str, Any]:
        if not path.exists():
            return default
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError):
            return default
        return data if isinstance(data, dict) else default

    def _write(self, path: Path, data: dict[str, Any]) -> None:
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        with tmp_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(tmp_path, path)

    def load_data_sources(self) -> list[dict[str, Any]]:
        data = self._read(self.data_sources_file, {"updated_at": None, "items": []})
        items = data.get("items", [])
        return items if isinstance(items, list) else []

    def update_data_source(self, source_id: str, **fields: Any) -> None:
        data = self._read(
            self.data_sources_file,
            {"updated_at": None, "description": "数据源信息文件", "items": []},
        )
        items = data.get("items", [])
        if not isinstance(items, list):
            items = []
        for item in items:
            if isinstance(item, dict) and item.get("id") == source_id:
                item.update(fields)
                break
        else:
            items.append({"id": source_id, **fields})
        data["items"] = items
        data["updated_at"] = now_iso()
        self._write(self.data_sources_file, data)

    def load_stocks(self) -> dict[str, Any]:
        return self._read(self.stocks_file, {"updated_at": None, "items": []})

    def load_sectors(self) -> dict[str, Any]:
        return self._read(self.sectors_file, {"updated_at": None, "sources": {}})

    def save_sector_items(
        self,
        source_id: str,
        source_name: str,
        items: list[dict[str, Any]],
        meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        data = self._read(
            self.sectors_file,
            {"updated_at": None, "description": "板块信息文件", "sources": {}},
        )
        sources = data.get("sources")
        if not isinstance(sources, dict):
            sources = {}
        timestamp = now_iso()
        entry: dict[str, Any] = {
            "source": source_id,
            "source_name": source_name,
            "fetched_at": timestamp,
            "count": len(items),
            "items": items,
        }
        if meta:
            entry.update(meta)
        sources[source_id] = entry
        data["sources"] = sources
        data["updated_at"] = timestamp
        self._write(self.sectors_file, data)
        self.update_data_source(
            source_id,
            status="enabled",
            last_fetched_at=timestamp,
            last_count=len(items),
            last_error=None,
        )
        return entry
