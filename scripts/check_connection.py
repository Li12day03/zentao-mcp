#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from zentao_client import check_connection


def main() -> int:
    parser = argparse.ArgumentParser(description="测试禅道连接")
    parser.add_argument("--account", required=True, help="禅道账号")
    parser.add_argument("--password", required=True, help="禅道密码")
    args = parser.parse_args()
    result = check_connection(account=args.account, password=args.password)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
