#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
threshold_sensitivity.py — 分级/闸门阈值敏感性分析（零依赖，Python 3.9+，2.0.0）

规程：../references/opc-verification-protocol.md §2。
数据是**合成演示数据**（synthetic: true），只用于检查阈值稳健性，
不证明阈值在真实市场分布下的业务合理性，不构成任何市场结论。

退出码：0 = 通过；1 = 有 FAIL；2 = 环境错误。
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLKIT = HERE.parent
VERSION = "2.0.0"

# 合成数据：4 个机会 × 10 维，全部显式标注为合成，不含任何真实项目名。
SYNTHETIC = [
    {"name": "合成机会-头部", "market": 5, "pain": 5, "gap": 4, "willingness": 5,
     "marketSize": 5, "competitionFriend": 4, "profit": 5, "resourceMatch": 5, "growth": 4, "risk": 4},
    {"name": "合成机会-临界", "market": 4, "pain": 4, "gap": 3, "willingness": 4,
     "marketSize": 4, "competitionFriend": 3, "profit": 3, "resourceMatch": 3, "growth": 3, "risk": 3},
    {"name": "合成机会-闸门", "market": 4, "pain": 4, "gap": 3, "willingness": 4,
     "marketSize": 4, "competitionFriend": 3, "profit": 3, "resourceMatch": 1, "growth": 3, "risk": 3},
    {"name": "合成机会-低位", "market": 2, "pain": 2, "gap": 2, "willingness": 2,
     "marketSize": 2, "competitionFriend": 2, "profit": 2, "resourceMatch": 2, "growth": 2, "risk": 2},
]
DW = {"market": 0.25, "pain": 0.30, "gap": 0.25, "willingness": 0.20}
FW = {"marketSize": 0.30, "competitionFriend": 0.25, "profit": 0.15,
      "resourceMatch": 0.20, "growth": 0.10, "risk": 0.10}
BASE = {"S": 4.0, "A": 3.3, "B": 2.6}
GATE_BASE = 2


def combined(o):
    d = sum(DW[k] * o[k] for k in DW)
    f = sum(FW[k] * o[k] for k in FW)
    return 0.45 * d + 0.55 * f


def grade(score, cut):
    return "S" if score >= cut["S"] else "A" if score >= cut["A"] else "B" if score >= cut["B"] else "C"


def gated(o, threshold):
    return any(o[k] < threshold for k in ("resourceMatch", "marketSize", "risk"))


def analyse(items, cut, gate_threshold):
    rows, dist = [], {"S": 0, "A": 0, "B": 0, "C": 0}
    for o in items:
        s = combined(o)
        g = grade(s, cut)
        t = gated(o, gate_threshold)
        final = "B" if (t and g in ("S", "A")) else g
        dist[final] += 1
        rows.append({"name": o["name"], "combined": round(s, 3), "raw_grade": g,
                     "gate_triggered": t, "final_grade": final})
    return rows, dist


def run_analysis(items=None, deltas=(-0.2, 0.0, 0.2), gate_thresholds=(1, 2, 3)):
    items = SYNTHETIC if items is None else items
    errs = []
    dims = set(DW) | set(FW)
    for i, o in enumerate(items):
        miss = [d for d in dims if d not in o]
        if miss:
            errs.append(f"合成数据第 {i+1} 项缺维: {miss}")
        else:
            for d in dims:
                v = o[d]
                if not isinstance(v, (int, float)) or isinstance(v, bool) or not (1 <= v <= 5):
                    errs.append(f"合成数据第 {i+1} 项 {d} 越界: {v}")
    if errs:
        return {}, errs
    out = {
        "version": VERSION,
        "synthetic": True,
        "disclaimer": "全部为合成演示数据，仅用于阈值稳健性检查，不构成市场结论，不证明业务合理性",
        "opportunity_count": len(items),
        "grade_threshold_sensitivity": [],
        "gate_threshold_sensitivity": [],
        "base_grades": None,
    }
    base_rows, base_dist = analyse(items, BASE, GATE_BASE)
    out["base_grades"] = {"cutoffs": BASE, "gate_threshold": GATE_BASE,
                          "distribution": base_dist, "rows": base_rows}
    for delta in deltas:
        cut = {k: round(v + delta, 3) for k, v in BASE.items()}
        rows, dist = analyse(items, cut, GATE_BASE)
        changed = [r["name"] for r, b in zip(rows, base_rows) if r["raw_grade"] != b["raw_grade"]]
        out["grade_threshold_sensitivity"].append(
            {"delta": delta, "cutoffs": cut, "distribution": dist, "changed_grade": changed,
             "changed_count": len(changed)})
    for gt in gate_thresholds:
        rows, dist = analyse(items, BASE, gt)
        out["gate_threshold_sensitivity"].append(
            {"gate_threshold": gt,
             "triggered": [r["name"] for r in rows if r["gate_triggered"]],
             "distribution": dist})
    return out, []


def self_test() -> int:
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    r, e = run_analysis()
    check("绿证 合成数据全维度合法", e == [])
    check("绿证 读数标注 synthetic", r.get("synthetic") is True and "不构成市场结论" in r["disclaimer"])
    check("绿证 三档阈值 × 三档闸门均产出", len(r["grade_threshold_sensitivity"]) == 3
          and len(r["gate_threshold_sensitivity"]) == 3)
    check("绿证 基线等级分布可计", sum(r["base_grades"]["distribution"].values()) == 4)
    check("绿证 闸门阈值升高触发数不减",
          [len(x["triggered"]) for x in r["gate_threshold_sensitivity"]]
          == sorted(len(x["triggered"]) for x in r["gate_threshold_sensitivity"]))

    import copy
    b1 = copy.deepcopy(SYNTHETIC)
    b1[0].pop("risk")
    _r1, e1 = run_analysis(b1)
    check("红证 R1 缺维 → 判红", any("缺维" in x for x in e1))
    b2 = copy.deepcopy(SYNTHETIC)
    b2[1]["pain"] = 0
    _r2, e2 = run_analysis(b2)
    check("红证 R2 越界 → 判红", any("越界" in x for x in e2))
    print("--- threshold_sensitivity 自检: %s ---" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="OPC 阈值敏感性分析 2.0.0")
    ap.add_argument("--data", help="可选：真实数据 JSON（数组，每项含 name + 10 维）")
    ap.add_argument("--out", help="读数输出 JSON")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    items = None
    if args.data:
        try:
            items = json.loads(Path(args.data).read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[FAIL] 数据不可读: {e}")
            return 2
    reading, errs = run_analysis(items)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    reading["synthetic"] = items is None
    if items is not None:
        reading["disclaimer"] = ("外部数据集模式：仅报告阈值稳健性统计，业务合理性需结合 expert_grade 与来源列人工对照；"
                                 "本脚本不替代专家判断，不生成市场结论")
    text = json.dumps(reading, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"[OK]   读数已写入 {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
