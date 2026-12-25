#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from bug_flow import confirm_message
from zentao_client import ZentaoClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Bug 修改完成后，后台展示确认信息")
    parser.add_argument("bug_id", type=int, nargs="?", default=7253, help="Bug ID，默认 7253")
    parser.add_argument("--account", required=True, help="禅道账号")
    parser.add_argument("--password", required=True, help="禅道密码")
    parser.add_argument("--reason", required=True, help="问题原因")
    parser.add_argument("--solution", required=True, help="解决方法")
    args = parser.parse_args()

    bug = ZentaoClient(account=args.account, password=args.password).get_bug(args.bug_id)
    print(confirm_message(bug["id"], str(bug.get("title") or ""), args.reason, args.solution))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
