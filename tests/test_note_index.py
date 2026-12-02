"""note_index 单元测试：增量同步、FTS/LIKE 搜索与统计。"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from note_index import index_stats, search_index, sync_index


class NoteIndexTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "vault"
        self.root.mkdir()
        self.db = Path(self._tmp.name) / "index.sqlite3"
        (self.root / "a.md").write_text("# 机器学习\n梯度下降与反向传播\n", encoding="utf-8")
        (self.root / "b.md").write_text("python notes about webdav\n", encoding="utf-8")
        (self.root / ".obsidian").mkdir()
        (self.root / ".obsidian" / "x.md").write_text("hidden machine", encoding="utf-8")

    def test_sync_and_stats(self):
        stats = sync_index(self.db, self.root, 1024 * 1024)
        self.assertEqual(stats["indexed"], 2)
        self.assertEqual(stats["added"], 2)
        self.assertIn(stats["tokenizer"], {"trigram", "unicode61", "none"})
        info = index_stats(self.db)
        self.assertIsNotNone(info)
        assert info is not None
        self.assertEqual(info["notes"], 2)

    def test_search_english(self):
        sync_index(self.db, self.root)
        results = search_index(self.db, "webdav")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["path"], "b.md")

    def test_search_chinese(self):
        sync_index(self.db, self.root)
        results = search_index(self.db, "机器学习")
        self.assertTrue(results)
        self.assertEqual(results[0]["path"], "a.md")

    def test_short_chinese_uses_like(self):
        sync_index(self.db, self.root)
        results = search_index(self.db, "机器")
        self.assertTrue(results)
        self.assertEqual(results[0]["path"], "a.md")

    def test_incremental_update(self):
        sync_index(self.db, self.root)
        path = self.root / "b.md"
        path.write_text("now mentions 机器学习 too", encoding="utf-8")
        stamp = time.time() + 5
        os.utime(path, (stamp, stamp))
        stats = sync_index(self.db, self.root)
        self.assertEqual(stats["updated"], 1)
        self.assertEqual(stats["added"], 0)
        self.assertEqual(len(search_index(self.db, "机器学习")), 2)

    def test_deleted_file_removed(self):
        sync_index(self.db, self.root)
        (self.root / "b.md").unlink()
        stats = sync_index(self.db, self.root)
        self.assertEqual(stats["removed"], 1)
        self.assertEqual(search_index(self.db, "webdav"), [])

    def test_hidden_not_indexed(self):
        sync_index(self.db, self.root)
        self.assertEqual(search_index(self.db, "hidden"), [])

    def test_missing_db_returns_empty(self):
        self.assertEqual(search_index(self.db, "anything"), [])

    def test_empty_keyword(self):
        sync_index(self.db, self.root)
        self.assertEqual(search_index(self.db, "   "), [])

    def test_index_stats_none_for_missing(self):
        self.assertIsNone(index_stats(self.db))

    def test_frontmatter_skipped_for_title(self):
        (self.root / "fm.md").write_text(
            "---\ntags: [study]\n---\n\n# 信号与系统\n傅里叶变换\n",
            encoding="utf-8",
        )
        sync_index(self.db, self.root)
        conn = sqlite3.connect(str(self.db))
        try:
            row = conn.execute("SELECT title FROM notes WHERE path='fm.md'").fetchone()
        finally:
            conn.close()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "信号与系统")

    def test_filename_match_found_alongside_body_match(self):
        (self.root / "机器学习计划.md").write_text("待补充\n", encoding="utf-8")
        sync_index(self.db, self.root)
        paths = [item["path"] for item in search_index(self.db, "机器学习", limit=5)]
        self.assertIn("a.md", paths)
        self.assertIn("机器学习计划.md", paths)

    def test_corrupted_db_rebuilt_automatically(self):
        self.db.write_bytes(b"not a valid sqlite database file")
        stats = sync_index(self.db, self.root)
        self.assertEqual(stats["indexed"], 2)
        results = search_index(self.db, "机器学习")
        self.assertEqual(results[0]["path"], "a.md")

    def test_v1_schema_migrates_to_v2(self):
        # 构造旧版 v1 索引结构（无 schema_version，note_fts 只有 title/body 两列）
        conn = sqlite3.connect(str(self.db))
        try:
            conn.executescript(
                """
                CREATE TABLE notes (
                    id INTEGER PRIMARY KEY,
                    path TEXT NOT NULL UNIQUE,
                    mtime REAL NOT NULL,
                    size INTEGER NOT NULL,
                    title TEXT NOT NULL DEFAULT '',
                    body TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE VIRTUAL TABLE note_fts USING fts5(title, body, tokenize='trigram');
                INSERT INTO meta(key, value) VALUES('tokenizer', 'trigram');
                """
            )
        finally:
            conn.close()

        (self.root / "机器学习指南.md").write_text("目录\n", encoding="utf-8")
        stats = sync_index(self.db, self.root)
        self.assertEqual(stats["indexed"], 3)
        paths = [item["path"] for item in search_index(self.db, "机器学习", limit=5)]
        self.assertIn("机器学习指南.md", paths)


if __name__ == "__main__":
    unittest.main()
