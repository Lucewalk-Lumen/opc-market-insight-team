#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
evidence_probe.py — [E#] 证据结构自检探针（零依赖，Python 3.9+，2.0.0）

规程：../references/opc-verification-protocol.md §1。
解析证据底盘 Markdown 中的 [E#] 表格行，校验：编号连续、无重复、来源标注非空；
「未找到 / 待验证-假设」项单独计数。探针不读取、不依赖任何本机目录。
能证明证据表的结构合规；不能证明来源内容的真实性与语义相关性。

退出码：0 = 通过；1 = 有 FAIL；2 = 环境错误。
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLKIT = HERE.parent
VERSION = "2.0.0"

ROW_RE = re.compile(r"^\|\s*\[E(\d+)\]\s*\|([^|]*)\|", re.M)
ANY_ID_RE = re.compile(r"\[E(\d+)\]")


def probe(chassis: Path) -> tuple:
    """返回 (读数 dict, 错误列表)。"""
    chassis = Path(chassis)
    if not chassis.is_file():
        return {}, [f"证据底盘缺失: {chassis}"]
    txt = chassis.read_text(encoding="utf-8")
    rows = ROW_RE.findall(txt)
    all_ids = sorted({int(n) for n in ANY_ID_RE.findall(txt)})
    errs = []
    if not rows:
        errs.append("证据底盘无 [E#] 表格行")

    seen, sourced, source_missing, not_found = [], 0, [], 0
    for num, cell in rows:
        n = int(num)
        seen.append(n)
        token = cell.strip()
        if not token:
            source_missing.append(f"[E{n}] 来源标注为空")
            continue
        if "未找到" in token or "待验证-假设" in token:
            not_found += 1
            continue
        sourced += 1

    if seen:
        expected = list(range(1, max(seen) + 1))
        missing = sorted(set(expected) - set(seen))
        dup = sorted({n for n in seen if seen.count(n) > 1})
        if missing:
            errs.append(f"证据编号不连续，缺: {missing}")
        if dup:
            errs.append(f"证据编号重复: {dup}")
    else:
        missing, dup = [], []
    errs += source_missing

    reading = {
        "version": VERSION,
        "sample_scope": "证据表结构自检（不读取任何本机目录）",
        "chassis": str(chassis),
        "evidence_rows": len(rows),
        "evidence_ids": len(all_ids),
        "continuous": not missing,
        "missing_ids": missing,
        "duplicate_ids": dup,
        "sourced": sourced,
        "source_missing_count": len(source_missing),
        "not_found_or_assumption": not_found,
        "source_missing": source_missing,
        "all_pass": not errs,
    }
    return reading, errs


def self_test() -> int:
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    tmp = Path(tempfile.mkdtemp(prefix="opc-evidence-"))
    try:
        good = tmp / "chassis.md"
        good.write_text(
            "# 证据底盘\n\n| 证据编号 | 来源 / 标题 | 要点 |\n|---|---|---|\n"
            "| [E1] | 会话资料《演示文档》 | 演示来源 A |\n"
            "| [E2] | 用户口述 | 演示来源 B |\n"
            "| [E3] | 公开检索（2026-11-15） | 演示来源 C |\n"
            "| [E4] | 未找到 | 外部资产未连接 |\n", encoding="utf-8")
        r, e = probe(good)
        check("绿证 来源标注齐全通过", e == [] and r["sourced"] == 3)
        check("绿证 未找到单独计数", r["not_found_or_assumption"] == 1)
        check("绿证 编号连续", r["continuous"] is True)

        bad = tmp / "bad.md"
        bad.write_text(good.read_text(encoding="utf-8").replace("| [E2] | 用户口述 |", "| [E2] |  |"), encoding="utf-8")
        r2, e2 = probe(bad)
        check("红证 R1 来源标注为空 → 判红", any("来源标注为空" in x for x in e2))

        bad2 = tmp / "bad2.md"
        bad2.write_text(good.read_text(encoding="utf-8").replace("| [E3] |", "| [E5] |"), encoding="utf-8")
        r3, e3 = probe(bad2)
        check("红证 R2 编号断号 → 判红", any("不连续" in x for x in e3))

        bad3 = tmp / "bad3.md"
        bad3.write_text(good.read_text(encoding="utf-8").replace("| [E4] |", "| [E2] |"), encoding="utf-8")
        _r4, e4 = probe(bad3)
        check("红证 R3 编号重复 → 判红", any("重复" in x for x in e4))

        r5, e5 = probe(good)
        check("回绿 还原后再次通过", e5 == [] and r5["all_pass"] is True)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print("--- evidence_probe 自检: %s ---" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="OPC 证据结构自检探针 2.0.0")
    ap.add_argument("--chassis", help="证据底盘 Markdown")
    ap.add_argument("--out", help="读数输出 JSON")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.chassis:
        print("[FAIL] 需 --chassis（或用 --self-test）")
        return 2
    reading, errs = probe(Path(args.chassis))
    for k, v in reading.items():
        print(f"  {k}: {v}")
    for e in errs:
        print(f"[FAIL] {e}")
    if args.out:
        Path(args.out).write_text(json.dumps(reading, ensure_ascii=False, indent=2), encoding="utf-8")
    print("--- evidence_probe: %s ---" % ("PASS" if not errs else "FAIL"))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
