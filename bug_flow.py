from __future__ import annotations

import sys


def confirm_message(bug_id: int | str, title: str, reason: str, solution: str) -> str:
    return f"BUG ID：{bug_id}\n标题：{title}\n原因：{reason}\n解决方法：{solution}"


def show_confirm(bug_id: int | str, title: str, reason: str, solution: str) -> str:
    message = confirm_message(bug_id, title, reason, solution)
    print(message, file=sys.stderr)
    return message
