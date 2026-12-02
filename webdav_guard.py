"""WebDAV WSGI 中间件。

在 WsgiDAV 之前做三件事：
1. 用 realpath 校验请求路径没有越出笔记库（防符号链接逃逸）；
2. 只读模式下拒绝所有写方法；
3. 拒绝写入 .obsidian/plugins、community-plugins.json 与 .git。
"""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

try:  # 包方式（AstrBot 正常加载方式）
    from .vault_paths import is_protected_dav_write, is_within
except ImportError:  # pragma: no cover - 兼容脚本方式加载
    from vault_paths import is_protected_dav_write, is_within  # type: ignore[no-redef]

MUTATING_METHODS = frozenset(
    {
        "PUT",
        "DELETE",
        "MKCOL",
        "MOVE",
        "COPY",
        "PROPPATCH",
        "LOCK",
        "UNLOCK",
    }
)


def _forbidden(start_response, reason: str):
    body = f"403 Forbidden: {reason}\n".encode()
    start_response(
        "403 Forbidden",
        [
            ("Content-Type", "text/plain; charset=utf-8"),
            ("Content-Length", str(len(body))),
        ],
    )
    return [body]


def _path_variants(raw: str) -> tuple[str, ...]:
    """同时检查原始路径与 URL 解码路径，兼顾 PEP 3333 已解码值与单/双重编码请求。"""
    text = raw or "/"
    decoded = unquote(text)
    if decoded == text:
        return (text,)
    return (text, decoded)


class DavGuard:
    """路径越界、只读模式与危险写入保护。"""

    def __init__(self, app, root: Path, read_only: bool = False) -> None:
        self.app = app
        self.root = Path(root)
        self.read_only = read_only

    def _is_path_within(self, path: str) -> bool:
        normalized = path.replace("\\", "/").lstrip("/")
        return is_within(self.root, Path(os.path.join(str(self.root), normalized)))

    def __call__(self, environ, start_response):
        raw_path = environ.get("PATH_INFO") or "/"
        path_variants = _path_variants(raw_path)
        for candidate in path_variants:
            if not self._is_path_within(candidate):
                return _forbidden(start_response, "路径越界")

        method = (environ.get("REQUEST_METHOD") or "GET").upper()
        if method in MUTATING_METHODS:
            if self.read_only:
                return _forbidden(start_response, "WebDAV 处于只读模式")

            targets = list(path_variants)
            destination = environ.get("HTTP_DESTINATION")
            if destination:
                dest_variants = _path_variants(urlsplit(destination).path or "/")
                for dest_candidate in dest_variants:
                    if not self._is_path_within(dest_candidate):
                        return _forbidden(start_response, "目标路径越界")
                targets.extend(dest_variants)

            for target in targets:
                if is_protected_dav_write(target, method=method):
                    return _forbidden(start_response, "禁止写入敏感目录")

        return self.app(environ, start_response)
