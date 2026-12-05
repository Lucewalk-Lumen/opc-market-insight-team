#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
downstream_handoff.py — 立项建议卡机器可读交接物（零依赖，Python 3.9+，2.0.0）

契约：../references/opc-downstream-handoff.md（契约级联调，非真机联调）。
把 p4-score-result.json + 7 字段商业模型卡组装为下游可消费的 handoff JSON，
并校验字段齐全、推荐机会合法、字段可溯源。

退出码：0 = 通过；1 = 有 FAIL；2 = 环境错误。
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLKIT = HERE.parent
EXAMPLES = TOOLKIT / "examples"
VERSION = "2.0.0"

REQUIRED_7 = ["目标客户", "核心痛点", "交付物", "收入模式", "主要成本", "你的不可替代点", "最大风险"]
EXTENDED = ["定价与结构", "关键动作"]
VALIDATION_7D = ["动作", "成功标准", "失败信号", "转向"]
DISCLAIMER = "本交接物为契约级产物，需下游包安装后实测接手；生成 JSON 不等于端到端打通。"


def run_checks(score: dict, canvas: dict) -> list:
    """返回错误列表；空 = 通过。供门禁与绿红双证调用。"""
    errs = []
    bm = canvas.get("business_model_canvas", {})
    for f in REQUIRED_7:
        if not str(bm.get(f, "")).strip():
            errs.append(f"7 字段缺失或为空: {f}")
    for f in EXTENDED:
        if f not in canvas.get("extended_canvas", {}):
            errs.append(f"9 字段扩展缺: {f}")
    for f in VALIDATION_7D:
        if f not in canvas.get("validation_7d", {}):
            errs.append(f"7 天验证缺字段: {f}")
    mapping = canvas.get("field_mapping", {})
    for f in REQUIRED_7:
        m = mapping.get(f)
        if not isinstance(m, dict) or not m.get("source") or not m.get("section"):
            errs.append(f"字段缺溯源映射: {f}")

    recs = score.get("opportunities", [])
    ranked = [r for r in recs if r.get("evaluated") is True]
    top = next((r for r in ranked if r.get("rank") == 1), None)
    if not ranked:
        errs.append("打分结果中无任何已评估机会，不得产出推荐")
    elif top is None:
        errs.append("打分结果缺 rank=1 记录")
    else:
        rec = canvas.get("recommended_opportunity", {})
        if rec.get("name") != top["name"]:
            errs.append(f"推荐机会与 rank=1 不一致: {rec.get('name')} != {top['name']}")
        if rec.get("grade") != top["grade"]:
            errs.append("推荐机会分级与打分结果不一致")
        if rec.get("score_source") != "p4-score-result.json":
            errs.append("打分来源未登记")
    if canvas.get("disclaimer") != DISCLAIMER:
        errs.append("缺契约级/非真机声明")
    return errs


def build(score: dict, canvas: dict) -> dict:
    recs = [r for r in score.get("opportunities", []) if r.get("evaluated") is True]
    top = next((r for r in recs if r.get("rank") == 1), None)
    return {
        "contract_version": VERSION,
        "handoff_type": "opc-launch-intake",
        "source_run_id": canvas.get("source_run_id", "not_collected"),
        "validation_mode": "contract-level",
        "recommended_opportunity": {
            "name": top["name"] if top else None,
            "grade": top["grade"] if top else None,
            "combined": top["combined"] if top else None,
            "gate_triggered": top["gate_triggered"] if top else None,
            "score_source": "p4-score-result.json",
        },
        "business_model_canvas": canvas.get("business_model_canvas", {}),
        "extended_canvas": canvas.get("extended_canvas", {}),
        "validation_7d": canvas.get("validation_7d", {}),
        "evidence_refs": canvas.get("evidence_refs", []),
        "assumptions": canvas.get("assumptions", []),
        "field_mapping": canvas.get("field_mapping", {}),
        "unevaluated_opportunities": [r["name"] for r in score.get("opportunities", [])
                                      if not r.get("evaluated")],
        "disclaimer": DISCLAIMER,
    }


def self_test() -> int:
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    score = {
        "version": VERSION,
        "opportunities": [
            {"name": "演示机会A", "evaluated": True, "combined": 4.1, "grade": "S", "gate_triggered": False, "rank": 1},
            {"name": "演示机会B", "evaluated": True, "combined": 3.4, "grade": "A", "gate_triggered": True, "rank": 2},
            {"name": "演示机会C", "evaluated": False, "missing_blocks": ["可行性块"]},
        ],
    }
    canvas = {
        "source_run_id": "20261115-103300-selftest",
        "recommended_opportunity": {"name": "演示机会A", "grade": "S", "score_source": "p4-score-result.json"},
        "business_model_canvas": {f: f"演示-{f}" for f in REQUIRED_7},
        "extended_canvas": {f: f"演示-{f}" for f in EXTENDED},
        "validation_7d": {f: f"演示-{f}" for f in VALIDATION_7D},
        "evidence_refs": ["[E1]"],
        "assumptions": ["H1"],
        "field_mapping": {f: {"source": "p2-user-persona.md", "section": "1"} for f in REQUIRED_7},
        "disclaimer": DISCLAIMER,
    }
    check("绿证 7 字段 + 映射 + 推荐一致 → 通过", run_checks(score, canvas) == [])
    hand = build(score, canvas)
    check("绿证 交接物含未评估机会清单", hand["unevaluated_opportunities"] == ["演示机会C"])
    check("绿证 交接物标注 contract-level", hand["validation_mode"] == "contract-level")

    cases = [
        ("删一个 7 字段", lambda c: c["business_model_canvas"].pop("最大风险"), "7 字段缺失"),
        ("删字段溯源", lambda c: c["field_mapping"].pop("目标客户"), "缺溯源映射"),
        ("推荐未评估机会", lambda c: c["recommended_opportunity"].__setitem__("name", "演示机会C"), "不一致"),
        ("删非真机声明", lambda c: c.__setitem__("disclaimer", ""), "缺契约级"),
    ]
    for i, (label, mutate, expect) in enumerate(cases, 1):
        import copy
        c = copy.deepcopy(canvas)
        mutate(c)
        errs = run_checks(score, c)
        check(f"红证 R{i} {label} → 判红", any(expect in e for e in errs))

    empty_score = {"opportunities": [{"name": "演示机会C", "evaluated": False}]}
    check("红证 R5 无已评估机会 → 判红",
          any("无任何已评估机会" in e for e in run_checks(empty_score, canvas)))
    print("--- downstream_handoff 自检: %s ---" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="OPC 立项建议卡交接物 2.0.0")
    ap.add_argument("--score", help="p4-score-result.json")
    ap.add_argument("--canvas", help="商业模型卡 JSON")
    ap.add_argument("--out", help="交接物输出路径")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.score or not args.canvas:
        print("[FAIL] 需 --score 与 --canvas（或用 --self-test）")
        return 2
    try:
        score = json.loads(Path(args.score).read_text(encoding="utf-8"))
        canvas = json.loads(Path(args.canvas).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[FAIL] 输入不可读: {e}")
        return 2
    errs = run_checks(score, canvas)
    for e in errs:
        print(f"[FAIL] {e}")
    if errs:
        return 1
    out = build(score, canvas)
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK]   已生成交接物: {args.out}")
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
