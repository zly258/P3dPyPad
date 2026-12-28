#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 Git 提交信息是否符合 "英文 Conventional 前缀 + 中文描述" 规范。

用法：
    python tools/check_commit_msg.py <commit-msg-file>

规则：
    <type>(<scope>)?!?: <中文描述>
    - type 必填，英文 Conventional Commits 类型；
    - scope 可选，限英文/数字/下划线/逗号/点/斜杠/连字符；
    - 描述必须包含至少一个中文字符；
    - Merge / Revert / fixup! / squash! / amend! 自动放行。

特殊场景可用 `git commit --no-verify` 跳过本检查。
"""

import re
import sys

ALLOWED_TYPES = (
    "feat", "fix", "docs", "style", "refactor", "perf",
    "test", "build", "ci", "chore", "revert", "release", "data",
)

SUBJECT_RE = re.compile(
    r"^(?P<type>[a-zA-Z]+)"
    r"(?:\((?P<scope>[A-Za-z0-9_,.\-/]+)\))?"
    r"!?:"
    r"\s+(?P<desc>\S.*)$"
)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# 无需校验的特殊提交前缀
BYPASS_PREFIXES = (
    "Merge ",
    "Revert ",
    "Reapply ",
    "fixup! ",
    "squash! ",
    "amend! ",
)

USAGE = """\
提交信息格式错误：应使用 "英文 type(scope): 中文描述"
  示例: fix(pygui): 修复发布审计弹窗参数
        docs(readme): 更新下载说明与架构图
  type 可选值: {types}
  规则: 描述中必须包含中文字符；合并/回滚/fixup 提交自动放行。
  确需跳过校验请使用: git commit --no-verify
""".format(types=" / ".join(ALLOWED_TYPES))


def read_subject(path):
    """读取提交信息文件的首个有效行（跳过注释与 diff 分隔线之后内容）。"""
    with open(path, "r", encoding="utf-8", errors="replace") as fp:
        lines = fp.read().splitlines()
    for raw in lines:
        line = raw.rstrip("\r\n")
        if line.startswith("# ------------------------ >8 ------------------------"):
            break
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        return line.strip()
    return ""


def validate(subject):
    """校验单行提交主题，返回错误信息列表（为空表示通过）。"""
    if not subject:
        return ["提交信息不能为空。"]
    if subject.startswith(BYPASS_PREFIXES):
        return []

    m = SUBJECT_RE.match(subject)
    if not m:
        return ["第一行不符合 <type>(<scope>): <描述> 格式：%s" % subject]

    errors = []
    if m.group("type").lower() not in ALLOWED_TYPES:
        errors.append("未知的提交类型 %r（可选: %s）" % (
            m.group("type"), " / ".join(ALLOWED_TYPES)))
    if not CJK_RE.search(m.group("desc")):
        errors.append("描述必须包含中文字符：%s" % m.group("desc"))
    return errors


def main(argv):
    if len(argv) != 2:
        print("用法: python tools/check_commit_msg.py <commit-msg-file>", file=sys.stderr)
        return 2
    subject = read_subject(argv[1])
    errors = validate(subject)
    if not errors:
        return 0
    print("[commit-msg] 提交被拒绝：", file=sys.stderr)
    for err in errors:
        print("  - " + err, file=sys.stderr)
    print("", file=sys.stderr)
    print(USAGE, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
