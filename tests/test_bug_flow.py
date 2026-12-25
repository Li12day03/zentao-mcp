from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from bug_flow import confirm_message
from zentao_client import client_from_headers, load_config, resolve_comment


class BugFlowTest(unittest.TestCase):
    def test_confirm_message(self) -> None:
        text = confirm_message(
            7253,
            "其他-官网文章-部分文章为下架状态时无上架按钮",
            "已下架文章没有上架按钮",
            "已下架状态也显示上架按钮",
        )
        self.assertEqual(
            text,
            "BUG ID：7253\n标题：其他-官网文章-部分文章为下架状态时无上架按钮\n原因：已下架文章没有上架按钮\n解决方法：已下架状态也显示上架按钮",
        )

    def test_resolve_comment_default_off(self) -> None:
        self.assertEqual(resolve_comment("原因A", "方法A", False), "")

    def test_resolve_comment_on(self) -> None:
        self.assertEqual(resolve_comment("原因A", "方法A", True), "原因：原因A\n解决方法：方法A")

    def test_requires_headers(self) -> None:
        with self.assertRaises(RuntimeError):
            client_from_headers({})
        with self.assertRaises(RuntimeError):
            client_from_headers(None)

    def test_uses_header_account(self) -> None:
        client = client_from_headers(
            {
                "x-zentao-account": "other-user",
                "x-zentao-password": "other-pass",
            }
        )
        self.assertEqual(client.config["account"], "other-user")
        self.assertEqual(client.config["password"], "other-pass")
        self.assertEqual(client.config["url"], load_config()["url"])

    def test_uses_header_overrides(self) -> None:
        client = client_from_headers(
            {
                "x-zentao-account": "other-user",
                "x-zentao-password": "other-pass",
                "x-zentao-url": "http://zentao.example.com",
                "x-zentao-product-id": "22",
                "x-zentao-resolve-comment": "true",
                "x-zentao-auto-resolve-bug": "true",
            }
        )
        self.assertEqual(client.config["url"], "http://zentao.example.com")
        self.assertEqual(client.config["product_id"], "22")
        self.assertEqual(client.config["resolve_comment"], "true")
        self.assertEqual(client.config["auto_resolve_bug"], "true")


if __name__ == "__main__":
    unittest.main()
