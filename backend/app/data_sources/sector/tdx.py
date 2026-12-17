"""通达信概念板块数据源（免费、无需登录）。

数据来源：通达信行情服务器 TCP 协议（默认端口 7709），核心是服务器上的板块文件
``block_gn.dat``（概念板块），其中每个板块包含板块名称和全部成分股代码。

协议要点（仅使用 Python 标准库）：
1. 建立 TCP 连接后先发送 3 个 setup 握手包；
2. 请求帧：``0c`` + 序号(4) + ``01`` + 长度(2)*2 + 类型(2) + 请求体；
3. 响应帧：16 字节头（前 12 字节保留，后 4 字节为压缩长度/原始长度），
   长度不同时使用 zlib 解压；
4. 板块文件分两步获取：先取元信息（文件大小），再按 30000 字节分块下载。

``block_gn.dat`` 格式：前 384 字节为文件头，随后 2 字节为板块数量；
每个板块固定占 2800 字节股票代码区（最多 400 只，每只 7 字节），
板块名 9 字节（GBK）、成分股数量 2 字节、板块类型 2 字节。
通达信概念板块没有数字代码，因此以板块名称作为板块标识。
"""

from __future__ import annotations

import socket
import struct
import time
import zlib
from typing import Any

from app.data_sources.sector.base import SectorDataSource, SectorInfo

SOURCE_URL = "tdx://block_gn.dat"
BLOCK_FILE = "block_gn.dat"
BLOCK_RECORD_SIZE = 2800
BLOCK_CODE_SIZE = 7
CHUNK_SIZE = 0x7530

# 可用的通达信行情服务器（2026-12-17 实测可连通）
DEFAULT_HOSTS: tuple[tuple[str, int], ...] = (
    ("115.238.56.198", 7709),
    ("115.238.90.165", 7709),
    ("60.12.136.250", 7709),
    ("180.153.18.170", 7709),
    ("60.191.117.167", 7709),
)

_SETUP_PACKETS = (
    bytes.fromhex("0c 02 18 93 00 01 03 00 03 00 0d 00 01"),
    bytes.fromhex("0c 02 18 94 00 01 03 00 03 00 0d 00 02"),
    bytes.fromhex(
        "0c 03 18 99 00 01 20 00 20 00 db 0f d5 d0 c9 cc d6 a4 a8 af "
        "00 00 00 8f c2 25 40 13 00 00 d5 00 c9 cc bd f0 d7 ea 00 00 00 02"
    ),
)


def _request_packet(prefix_hex: str, type_hex: str, body: bytes) -> bytes:
    """按通达信协议拼接请求帧（长度字段 = 请求体长度 + 2）。"""
    size = len(body) + 2
    return (
        bytes.fromhex(prefix_hex)
        + struct.pack("<HH", size, size)
        + bytes.fromhex(type_hex)
        + body
    )


class TdxHqClient:
    """通达信行情服务器最小客户端：板块文件下载、证券数量与证券列表查询。"""

    def __init__(
        self,
        hosts: tuple[tuple[str, int], ...] | list[tuple[str, int]] | None = None,
        *,
        timeout: float = 5.0,
        retries: int = 3,
    ) -> None:
        self.hosts = list(hosts) if hosts else list(DEFAULT_HOSTS)
        self.timeout = timeout
        self.retries = max(1, retries)
        self._sock: socket.socket | None = None
        self._host_index = 0

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def __enter__(self) -> "TdxHqClient":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _connect(self) -> None:
        errors: list[str] = []
        for offset in range(len(self.hosts)):
            index = (self._host_index + offset) % len(self.hosts)
            host, port = self.hosts[index]
            try:
                sock = socket.create_connection((host, port), timeout=self.timeout)
                sock.settimeout(self.timeout)
                self._sock = sock
                self._host_index = index
                for packet in _SETUP_PACKETS:
                    self._exchange(packet)
                return
            except Exception as exc:  # noqa: BLE001 - 逐个服务器尝试后统一报错
                errors.append(f"{host}:{port} {type(exc).__name__}: {exc}")
                self.close()
        raise RuntimeError("无法连接通达信行情服务器: " + "；".join(errors[:3]))

    def _recv_exact(self, size: int) -> bytes:
        assert self._sock is not None
        buf = bytearray()
        while len(buf) < size:
            chunk = self._sock.recv(size - len(buf))
            if not chunk:
                raise ConnectionError("通达信服务器断开连接")
            buf.extend(chunk)
        return bytes(buf)

    def _exchange(self, packet: bytes) -> bytes:
        assert self._sock is not None
        self._sock.sendall(packet)
        header = self._recv_exact(16)
        _, _, _, zip_size, raw_size = struct.unpack("<IIIHH", header)
        body = self._recv_exact(zip_size)
        if zip_size != raw_size:
            body = zlib.decompress(body)
        return body

    def _call(self, build_packet, parse_response):
        last_error: Exception | None = None
        for attempt in range(self.retries):
            try:
                if self._sock is None:
                    self._connect()
                return parse_response(self._exchange(build_packet()))
            except Exception as exc:  # noqa: BLE001 - 失败后换服务器重试
                last_error = exc
                self.close()
                self._host_index = (self._host_index + 1) % len(self.hosts)
                if attempt < self.retries - 1:
                    time.sleep(0.3 * (attempt + 1))
        raise RuntimeError(f"通达信请求失败: {type(last_error).__name__}: {last_error}")

    def get_security_count(self, market: int) -> int:
        """获取指定市场的证券数量（0=深圳，1=上海，2=北京）。"""

        def build() -> bytes:
            return (
                bytes.fromhex("0c 0c 18 6c 00 01 08 00 08 00 4e 04")
                + struct.pack("<H", market)
                + bytes.fromhex("75 c7 33 01")
            )

        def parse(body: bytes) -> int:
            return struct.unpack("<H", body[:2])[0]

        return self._call(build, parse)

    def get_security_list(self, market: int, start: int, count: int = 1000) -> list[dict[str, str]]:
        """获取指定市场从 start 开始的证券列表（新版协议，支持北交所）。"""

        def build() -> bytes:
            body = struct.pack("<HIII", market, start, count, 0)
            return _request_packet("0c 01 18 64 01 01", "4d 04", body)

        def parse(body: bytes) -> list[dict[str, str]]:
            total = struct.unpack("<H", body[:2])[0]
            pos = 2
            items: list[dict[str, str]] = []
            for _ in range(total):
                record = body[pos : pos + 37]
                pos += 37
                code = record[:6].decode("gbk", errors="replace").strip()
                name = record[8:16].decode("gbk", errors="replace").replace("\x00", "").strip()
                if code:
                    items.append({"code": code, "name": name})
            return items

        return self._call(build, parse)

    def get_block_file(self, filename: str) -> bytes:
        """下载服务器上的板块文件（如 block_gn.dat）。"""
        name_bytes = filename.encode("utf-8")

        def build_meta() -> bytes:
            body = struct.pack("<40s", name_bytes)
            return bytes.fromhex("0c 39 18 69 00 01 2a 00 2a 00 c5 02") + body

        def parse_meta(body: bytes) -> int:
            return struct.unpack("<I", body[:4])[0]

        size = self._call(build_meta, parse_meta)
        if not size:
            raise RuntimeError(f"通达信板块文件为空或不存在: {filename}")

        content = bytearray()
        start = 0
        while start < size:
            chunk_size = min(CHUNK_SIZE, size - start)

            def build_chunk(start: int = start, chunk_size: int = chunk_size) -> bytes:
                body = struct.pack("<II100s", start, chunk_size, name_bytes)
                return bytes.fromhex("0c 37 18 6a 00 01 6e 00 6e 00 b9 06") + body

            def parse_chunk(body: bytes) -> bytes:
                return body[4:]

            piece = self._call(build_chunk, parse_chunk)
            if not piece:
                raise RuntimeError(f"通达信板块文件下载中断: {filename} @ {start}")
            content.extend(piece)
            start += len(piece)
        return bytes(content[:size])


def parse_block_file(data: bytes) -> list[dict[str, Any]]:
    """解析通达信板块文件，返回 [{name, block_type, codes}]。"""
    if len(data) < 386:
        raise RuntimeError("通达信板块文件内容过短，无法解析")
    total = struct.unpack("<H", data[384:386])[0]
    pos = 386
    blocks: list[dict[str, Any]] = []
    for _ in range(total):
        if pos + 13 > len(data):
            raise RuntimeError("通达信板块文件解析越界")
        name = data[pos : pos + 9].decode("gbk", errors="ignore").rstrip("\x00").strip()
        pos += 9
        stock_count, block_type = struct.unpack("<HH", data[pos : pos + 4])
        pos += 4
        codes: list[str] = []
        for _ in range(stock_count):
            raw = data[pos : pos + BLOCK_CODE_SIZE]
            pos += BLOCK_CODE_SIZE
            code = raw.decode("gbk", errors="ignore").rstrip("\x00").strip()
            if code:
                codes.append(code)
        pos += BLOCK_RECORD_SIZE - stock_count * BLOCK_CODE_SIZE
        if name:
            blocks.append({"name": name, "block_type": block_type, "codes": codes})
    return blocks


def fetch_tdx_concept_blocks(
    *,
    timeout: float = 5.0,
    retries: int = 3,
    hosts: tuple[tuple[str, int], ...] | list[tuple[str, int]] | None = None,
) -> list[dict[str, Any]]:
    """从通达信行情服务器获取全部概念板块（block_gn.dat）及成分股代码。"""
    with TdxHqClient(hosts=hosts, timeout=timeout, retries=retries) as client:
        data = client.get_block_file(BLOCK_FILE)
    blocks = parse_block_file(data)
    if not blocks:
        raise RuntimeError("通达信概念板块文件解析失败：未找到任何板块")
    return blocks


class TdxSectorDataSource(SectorDataSource):
    """通达信板块数据源：从通达信行情服务器获取 block_gn.dat 全部概念板块。"""

    source_id = "tdx"
    source_name = "通达信"
    implemented = True
    source_url = SOURCE_URL

    def __init__(self, timeout: float = 15.0, retries: int = 3) -> None:
        self.timeout = timeout
        self.retries = retries

    def fetch_sectors(self) -> list[SectorInfo]:
        blocks = fetch_tdx_concept_blocks(timeout=min(self.timeout, 5.0), retries=self.retries)
        items: list[SectorInfo] = []
        seen: set[str] = set()
        for block in blocks:
            name = block["name"]
            if name in seen:
                continue
            seen.add(name)
            items.append(
                SectorInfo(
                    source="tdx",
                    code=name,
                    name=name,
                    category="concept",
                    constituent_count=len(block["codes"]),
                    extra={
                        "block_type": block["block_type"],
                        "block_file": BLOCK_FILE,
                    },
                )
            )
        if not items:
            raise RuntimeError("通达信概念板块解析失败：未找到任何概念板块")
        return items
