#!/usr/bin/env python3
"""OpenSpec 流程工具。

用法：
    python3 openspec/tools/openspec.py list            # 列出待归档变更与影响能力
    python3 openspec/tools/openspec.py validate        # 校验所有变更的结构与格式
    python3 openspec/tools/openspec.py validate <名称> # 校验单个变更
    python3 openspec/tools/openspec.py diff <名称>     # 预览该变更对基线的影响
    python3 openspec/tools/openspec.py archive <名称>  # 合并 delta 到基线并归档
    python3 openspec/tools/openspec.py rebuild         # 从归档重建全部基线规范

规范目录约定：
    openspec/specs/<capability>/spec.md        基线规范（当前系统真实行为）
    openspec/changes/<name>/proposal.md        变更提案（Why / What Changes / Impact）
    openspec/changes/<name>/tasks.md           任务清单
    openspec/changes/<name>/specs/<cap>/spec.md  规范增量（ADDED/MODIFIED/REMOVED）
    openspec/changes/archive/<name>/           已归档变更
"""

import argparse
import os
import re
import shutil
import sys
from typing import Dict, List, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS_DIR = os.path.join(ROOT, "specs")
CHANGES_DIR = os.path.join(ROOT, "changes")
ARCHIVE_DIR = os.path.join(CHANGES_DIR, "archive")

SECTION_RE = re.compile(r"^## (ADDED|MODIFIED|REMOVED) Requirements\s*$")
REQUIREMENT_RE = re.compile(r"^### Requirement: (.+?)\s*$")
SCENARIO_RE = re.compile(r"^#### Scenario: (.+?)\s*$")


class SpecError(Exception):
    pass


def _change_names() -> List[str]:
    if not os.path.isdir(CHANGES_DIR):
        return []
    names = [
        n for n in os.listdir(CHANGES_DIR)
        if n != "archive" and os.path.isdir(os.path.join(CHANGES_DIR, n))
    ]
    return sorted(names)


def _delta_files(change_dir: str) -> List[Tuple[str, str]]:
    """返回 [(capability, spec.md 路径)]。"""
    specs_root = os.path.join(change_dir, "specs")
    if not os.path.isdir(specs_root):
        return []
    out = []
    for cap in sorted(os.listdir(specs_root)):
        path = os.path.join(specs_root, cap, "spec.md")
        if os.path.isfile(path):
            out.append((cap, path))
    return out


def parse_delta(path: str) -> Dict[str, List[Tuple[str, str]]]:
    """解析增量文件，返回 {操作: [(需求名, 需求正文块)]}。"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    result: Dict[str, List[Tuple[str, str]]] = {"ADDED": [], "MODIFIED": [], "REMOVED": []}
    operation = None
    name = None
    buf: List[str] = []

    def flush():
        if operation and name is not None:
            result[operation].append((name, "\n".join(buf).rstrip()))

    for line in lines:
        sec = SECTION_RE.match(line)
        if sec:
            flush()
            operation, name, buf = sec.group(1), None, []
            continue
        req = REQUIREMENT_RE.match(line)
        if req:
            flush()
            if operation is None:
                raise SpecError(f"{path}: 需求 `{req.group(1)}` 出现在任何 ## 操作段落之前")
            name, buf = req.group(1), [line]
            continue
        if name is not None:
            buf.append(line)
    flush()
    return result


def parse_baseline(path: str) -> List[Tuple[str, str]]:
    """解析基线规范，返回有序的 [(需求名, 需求正文块)]。"""
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    out: List[Tuple[str, str]] = []
    name = None
    buf: List[str] = []
    for line in lines:
        req = REQUIREMENT_RE.match(line)
        if req:
            if name is not None:
                out.append((name, "\n".join(buf).rstrip()))
            name, buf = req.group(1), [line]
            continue
        if name is not None:
            buf.append(line)
    if name is not None:
        out.append((name, "\n".join(buf).rstrip()))
    return out


def validate_change(change: str) -> List[str]:
    """校验单个变更，返回问题列表（空表示通过）。"""
    problems: List[str] = []
    change_dir = os.path.join(CHANGES_DIR, change)
    if not os.path.isdir(change_dir):
        return [f"变更目录不存在: {change}"]

    for required in ("proposal.md", "tasks.md"):
        if not os.path.isfile(os.path.join(change_dir, required)):
            problems.append(f"{change}: 缺少 {required}")

    proposal = os.path.join(change_dir, "proposal.md")
    if os.path.isfile(proposal):
        text = open(proposal, encoding="utf-8").read()
        for heading in ("## Why", "## What Changes", "## Impact"):
            if heading not in text:
                problems.append(f"{change}/proposal.md: 缺少 `{heading}` 段落")

    deltas = _delta_files(change_dir)
    if not deltas:
        problems.append(f"{change}: 没有任何 specs/<capability>/spec.md 增量文件")

    for cap, path in deltas:
        try:
            parsed = parse_delta(path)
        except SpecError as e:
            problems.append(str(e))
            continue
        total = sum(len(v) for v in parsed.values())
        if total == 0:
            problems.append(f"{change}/{cap}: 增量文件中没有任何 `### Requirement:`")
        for op in ("ADDED", "MODIFIED"):
            for name, body in parsed[op]:
                if not SCENARIO_RE.search(body, 0) and "#### Scenario:" not in body:
                    problems.append(f"{change}/{cap}: 需求 `{name}` 缺少 `#### Scenario:`")
                elif "- **WHEN**" not in body or "- **THEN**" not in body:
                    problems.append(f"{change}/{cap}: 需求 `{name}` 的场景缺少 WHEN/THEN")
    return problems


def apply_delta(baseline: List[Tuple[str, str]], delta: Dict[str, List[Tuple[str, str]]],
                cap: str, change: str, strict: bool) -> List[Tuple[str, str]]:
    """把一个增量应用到基线需求列表上。"""
    index = {name: i for i, (name, _) in enumerate(baseline)}
    result = list(baseline)

    for name, body in delta["REMOVED"]:
        if name in index:
            result = [(n, b) for n, b in result if n != name]
            index = {n: i for i, (n, _) in enumerate(result)}
        elif strict:
            print(f"  [warn] {change}/{cap}: REMOVED 的需求 `{name}` 不在基线中")

    for name, body in delta["MODIFIED"]:
        if name in index:
            result[index[name]] = (name, body)
        else:
            result.append((name, body))
            index[name] = len(result) - 1
            if strict:
                print(f"  [warn] {change}/{cap}: MODIFIED 的需求 `{name}` 不在基线中，按新增处理")

    for name, body in delta["ADDED"]:
        if name in index:
            result[index[name]] = (name, body)
            if strict:
                print(f"  [warn] {change}/{cap}: ADDED 的需求 `{name}` 已存在，按覆盖处理")
        else:
            result.append((name, body))
            index[name] = len(result) - 1
    return result


def write_baseline(cap: str, requirements: List[Tuple[str, str]]) -> None:
    cap_dir = os.path.join(SPECS_DIR, cap)
    os.makedirs(cap_dir, exist_ok=True)
    header = (
        f"# {cap} 能力规范\n\n"
        "> 本文件由 `openspec/tools/openspec.py` 依据历次变更的规范增量自动合并生成。\n"
        "> 请勿直接编辑；需要调整行为时新建 `openspec/changes/<名称>/` 变更并归档。\n\n"
        "## Requirements\n\n"
    )
    body = "\n\n".join(b for _, b in requirements)
    with open(os.path.join(cap_dir, "spec.md"), "w", encoding="utf-8") as f:
        f.write(header + body + "\n")


def archived_order() -> List[str]:
    """归档目录按序号前缀排序，保证重放顺序稳定。"""
    if not os.path.isdir(ARCHIVE_DIR):
        return []
    return sorted(n for n in os.listdir(ARCHIVE_DIR) if os.path.isdir(os.path.join(ARCHIVE_DIR, n)))


def cmd_list(_args) -> int:
    pending = _change_names()
    print(f"待归档变更（{len(pending)}）:")
    for name in pending:
        caps = ", ".join(c for c, _ in _delta_files(os.path.join(CHANGES_DIR, name))) or "无"
        print(f"  - {name}  [{caps}]")
    archived = archived_order()
    print(f"\n已归档变更（{len(archived)}）:")
    for name in archived:
        print(f"  - {name}")
    if os.path.isdir(SPECS_DIR):
        caps = sorted(os.listdir(SPECS_DIR))
        print(f"\n基线能力（{len(caps)}）:")
        for cap in caps:
            reqs = parse_baseline(os.path.join(SPECS_DIR, cap, "spec.md"))
            print(f"  - {cap}: {len(reqs)} 条需求")
    return 0


def cmd_validate(args) -> int:
    targets = [args.change] if args.change else _change_names()
    all_problems: List[str] = []
    for name in targets:
        problems = validate_change(name)
        all_problems.extend(problems)
        status = "OK" if not problems else f"{len(problems)} 个问题"
        print(f"{name}: {status}")
        for p in problems:
            print(f"    - {p}")
    if all_problems:
        print(f"\n共 {len(all_problems)} 个问题")
        return 1
    print(f"\n全部 {len(targets)} 个变更校验通过")
    return 0


def cmd_diff(args) -> int:
    change_dir = os.path.join(CHANGES_DIR, args.change)
    if not os.path.isdir(change_dir):
        print(f"变更不存在: {args.change}")
        return 1
    for cap, path in _delta_files(change_dir):
        delta = parse_delta(path)
        print(f"\n[{cap}]")
        for op in ("ADDED", "MODIFIED", "REMOVED"):
            for name, _ in delta[op]:
                print(f"  {op:<9} {name}")
    return 0


def cmd_archive(args) -> int:
    change = args.change
    change_dir = os.path.join(CHANGES_DIR, change)
    if not os.path.isdir(change_dir):
        print(f"变更不存在: {change}")
        return 1

    problems = validate_change(change)
    if problems and not args.force:
        print(f"校验未通过，拒绝归档（可用 --force 跳过）:")
        for p in problems:
            print(f"  - {p}")
        return 1

    for cap, path in _delta_files(change_dir):
        baseline = parse_baseline(os.path.join(SPECS_DIR, cap, "spec.md"))
        merged = apply_delta(baseline, parse_delta(path), cap, change, strict=True)
        write_baseline(cap, merged)
        print(f"  更新基线 specs/{cap}/spec.md（{len(merged)} 条需求）")

    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    seq = len(archived_order()) + 1
    dest = os.path.join(ARCHIVE_DIR, f"{seq:03d}-{change}")
    shutil.move(change_dir, dest)
    print(f"已归档至 changes/archive/{os.path.basename(dest)}")
    return 0


def cmd_rebuild(_args) -> int:
    """从归档目录按序重放，重建全部基线规范。"""
    order = archived_order()
    if not order:
        print("归档为空，无需重建")
        return 0
    if os.path.isdir(SPECS_DIR):
        shutil.rmtree(SPECS_DIR)
    accumulated: Dict[str, List[Tuple[str, str]]] = {}
    for name in order:
        change_dir = os.path.join(ARCHIVE_DIR, name)
        for cap, path in _delta_files(change_dir):
            accumulated[cap] = apply_delta(
                accumulated.get(cap, []), parse_delta(path), cap, name, strict=False
            )
    for cap, reqs in sorted(accumulated.items()):
        write_baseline(cap, reqs)
        print(f"  specs/{cap}/spec.md: {len(reqs)} 条需求")
    print(f"已从 {len(order)} 个归档变更重建基线")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenSpec 流程工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列出变更与基线概况")

    p_validate = sub.add_parser("validate", help="校验变更结构")
    p_validate.add_argument("change", nargs="?", help="变更名称，省略则校验全部")

    p_diff = sub.add_parser("diff", help="预览变更对基线的影响")
    p_diff.add_argument("change")

    p_archive = sub.add_parser("archive", help="合并增量到基线并归档")
    p_archive.add_argument("change")
    p_archive.add_argument("--force", action="store_true", help="跳过校验强制归档")

    sub.add_parser("rebuild", help="从归档重建全部基线规范")

    args = parser.parse_args()
    handlers = {
        "list": cmd_list,
        "validate": cmd_validate,
        "diff": cmd_diff,
        "archive": cmd_archive,
        "rebuild": cmd_rebuild,
    }
    return handlers[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
