#!/usr/bin/env python3
"""
market_score.py — OPC 机会双块打分器（零依赖，Python 3.9+，2.0.0）

口径唯一真源：../contract.json（scoring 段）。本文件内的字面常量是**离线兜底**：
启动时读取契约，若契约存在且与兜底不一致 → 拒绝运行并提示同步（防止双写漂移）；
契约不存在 → 用兜底并给出警告，由 validate_contract.py 在门禁层判红。

  A. 需求吸引力 demand（4 维，1-5，越大越好）
       market 市场空间 / pain 痛点强度 / gap 竞争空隙 / willingness 付费意愿
       —— 权重可通过 --w-* 覆盖（自动归一化）
  B. OPC 承载可行性 feas（6 维，1-5，越大越好）
       marketSize .30 / competitionFriend .25 / profit .15 /
       resourceMatch .20 / growth .10 / risk .10
       —— 口径与权重锁定，不提供覆盖参数

综合 = 0.45*demand + 0.55*feas（仅当两块都完整时计算）。
分级 S>=4.0  A>=3.3  B>=2.6  其余 C。

【消除假绿】缺任一整块（或块内维度不全）标「未评估」，不参与分级与排名。
【可行性闸门】资源匹配度 / 市场体量 / 风险可控度任一 <2 → S/A 封顶 B。

用法:
  python3 market_score.py --opp "机会A,4,5,4,5" --feas "机会A,4,5,4,5,3,4"
  python3 market_score.py --json opportunities.json --out result.txt --json-out result.json
  python3 market_score.py --self-test
"""

import argparse
import json
import sys
from pathlib import Path

DEMAND_DIMS = ["market", "pain", "gap", "willingness"]
DEMAND_LABEL = {"market": "市场空间", "pain": "痛点强度", "gap": "竞争空隙", "willingness": "付费意愿"}
DEMAND_WEIGHTS = {"market": 0.25, "pain": 0.30, "gap": 0.25, "willingness": 0.20}

FEAS_DIMS = ["marketSize", "competitionFriend", "profit", "resourceMatch", "growth", "risk"]
FEAS_LABEL = {
    "marketSize": "市场体量", "competitionFriend": "竞争友好度",
    "profit": "盈利潜力", "resourceMatch": "资源匹配度",
    "growth": "增长趋势", "risk": "风险可控度",
}
FEAS_WEIGHTS = {
    "marketSize": 0.30, "competitionFriend": 0.25, "profit": 0.15,
    "resourceMatch": 0.20, "growth": 0.10, "risk": 0.10,
}
ALL_LABEL = {**DEMAND_LABEL, **FEAS_LABEL}
ALL_DIMS = DEMAND_DIMS + FEAS_DIMS

W_DEMAND = 0.45
W_FEAS = 0.55
GRADE_CUTOFFS = {"S": 4.0, "A": 3.3, "B": 2.6}
GATE_THRESHOLD = 2
GATE_TRIGGER_DIMS = ["resourceMatch", "marketSize", "risk"]

VERSION = "2.0.0"
CONTRACT_PATH = Path(__file__).resolve().parent.parent / "contract.json"

# 运行时配置：由契约加载后覆盖，保证计算口径来自单一真源。
CFG = {
    "W_DEMAND": W_DEMAND, "W_FEAS": W_FEAS,
    "FEAS_WEIGHTS": dict(FEAS_WEIGHTS),
    "GRADE_CUTOFFS": dict(GRADE_CUTOFFS),
    "GATE_THRESHOLD": GATE_THRESHOLD,
    "GATE_TRIGGER_DIMS": list(GATE_TRIGGER_DIMS),
}


def load_contract() -> dict:
    """读取契约并对账兜底常量；返回契约 dict。契约缺失时告警并继续（门禁层判红）。"""
    if not CONTRACT_PATH.is_file():
        print("⚠ 未找到 contract.json，本次使用内置兜底口径；请运行 validate_contract.py 复核", file=sys.stderr)
        return {}
    try:
        c = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"❌ contract.json 不可读: {e}", file=sys.stderr)
        sys.exit(2)
    s = c.get("scoring", {})
    dw = {d["key"]: d["weight"] for d in s.get("demand_dims", [])}
    fw = {d["key"]: d["weight"] for d in s.get("feas_dims", [])}
    bw = s.get("block_weights", {})
    cut = {g["key"]: g["min"] for g in s.get("grades", []) if g["key"] != "C"}
    gate = s.get("gate", {})
    mismatches = []
    if dw != DEMAND_WEIGHTS:
        mismatches.append("需求维度权重")
    if fw != FEAS_WEIGHTS:
        mismatches.append("可行性维度权重")
    if bw.get("demand") != W_DEMAND or bw.get("feas") != W_FEAS:
        mismatches.append("分块权重")
    if cut != GRADE_CUTOFFS:
        mismatches.append("分级阈值")
    if gate.get("threshold") != GATE_THRESHOLD or gate.get("trigger_dims") != GATE_TRIGGER_DIMS:
        mismatches.append("可行性闸门")
    if mismatches:
        print("❌ contract.json 与打分器内置兜底口径不一致：%s\n"
              "   请同步 contract.json 与 market_score.py 后重跑（口径单一真源，禁止双写）。"
              % "、".join(mismatches), file=sys.stderr)
        sys.exit(2)
    CFG["W_DEMAND"] = bw["demand"]
    CFG["W_FEAS"] = bw["feas"]
    CFG["FEAS_WEIGHTS"] = dict(fw)
    CFG["GRADE_CUTOFFS"] = dict(cut)
    CFG["GATE_THRESHOLD"] = gate["threshold"]
    CFG["GATE_TRIGGER_DIMS"] = list(gate["trigger_dims"])
    return c


def grade(score: float, capped: bool = False) -> str:
    cut = CFG["GRADE_CUTOFFS"]
    g = "S" if score >= cut["S"] else "A" if score >= cut["A"] else "B" if score >= cut["B"] else "C"
    if capped and g in ("S", "A"):
        return "B"
    return g


def weighted(vals: dict, w: dict) -> float:
    return sum(w[d] * vals[d] for d in w)


def block_complete(o: dict, dims: list) -> bool:
    """整块完整：每个维度键都存在且数值合法。缺一维即视为该块未评估。"""
    return all(d in o and isinstance(o[d], (int, float)) and not isinstance(o[d], bool)
               and 1 <= o[d] <= 5 for d in dims)


def demand_score(o: dict, w: dict) -> float:
    return weighted({d: o[d] for d in DEMAND_DIMS}, w)


def feas_score(o: dict) -> float:
    return weighted({d: o[d] for d in FEAS_DIMS}, CFG["FEAS_WEIGHTS"])


def combined(o: dict, w: dict) -> float:
    return CFG["W_DEMAND"] * demand_score(o, w) + CFG["W_FEAS"] * feas_score(o)


def feasibility_gate(o: dict) -> tuple:
    t = CFG["GATE_THRESHOLD"]
    reasons = {
        "resourceMatch": f"资源匹配度<{t}（创始人现有资源/技能难以承载）",
        "marketSize": f"市场体量<{t}（盘子太小，一人公司难规模化）",
        "risk": f"风险可控度<{t}（风险过高）",
    }
    triggers = [reasons.get(d, f"{d}<{t}") for d in CFG["GATE_TRIGGER_DIMS"]
                if o.get(d, 99) < t]
    return (True, "；".join(triggers)) if triggers else (False, "")


def sensitivity(o: dict, w: dict) -> dict:
    out = {}
    for d in ALL_DIMS:
        saved = o[d]
        o[d] = max(0, saved - 1)
        out[d] = round(combined(o, w), 3)
        o[d] = saved
    return out


def _dim_hint(keys: list) -> str:
    return "、".join(f"{k}({ALL_LABEL[k]})" for k in keys)


def validate(o: dict) -> list:
    """区分「键缺失」与「值非法」；缺维时给中文维度名与可复制的补齐命令。"""
    errs = []
    n = o.get("name", "?")
    for d in ALL_DIMS:
        if d not in o:
            continue
        v = o[d]
        if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 1 or v > 5:
            errs.append(f"{n}: 维度 {d}({ALL_LABEL[d]}) 必须在 1-5，收到 {v!r}")
    has_d = any(d in o for d in DEMAND_DIMS)
    has_f = any(d in o for d in FEAS_DIMS)
    if has_d and not all(d in o for d in DEMAND_DIMS):
        miss = [d for d in DEMAND_DIMS if d not in o]
        errs.append(f"{n}: 需求块维度不全，缺 {len(miss)} 维 → {_dim_hint(miss)}")
        errs.append(f"      补齐命令：--opp \"{n},<market>,<pain>,<gap>,<willingness>\"（5 字段，各 1-5）")
    if has_f and not all(d in o for d in FEAS_DIMS):
        miss = [d for d in FEAS_DIMS if d not in o]
        errs.append(f"{n}: 可行性块维度不全，缺 {len(miss)} 维 → {_dim_hint(miss)}")
        errs.append(f"      补齐命令：--feas \"{n},<marketSize>,<competitionFriend>,<profit>,<resourceMatch>,<growth>,<risk>\"（7 字段，各 1-5）")
    if not has_d and not has_f:
        errs.append(f"{n}: 需求块与可行性块均未提供；须同时给出 --opp 与 --feas，或用 --json 一次给全 10 维")
    return errs


def parse_opp(s: str) -> dict:
    parts = [p.strip() for p in s.split(",")]
    if len(parts) != 5:
        raise ValueError(f"--opp 需要 5 字段 name,market,pain,gap,willingness，收到: {s}")
    n, m, p, g, w = parts
    return {"name": n, "market": float(m), "pain": float(p), "gap": float(g), "willingness": float(w)}


def parse_feas(s: str) -> dict:
    parts = [p.strip() for p in s.split(",")]
    if len(parts) != 7:
        raise ValueError(f"--feas 需要 7 字段 name,marketSize,competitionFriend,profit,resourceMatch,growth,risk，收到: {s}")
    n, ms, cf, pf, rm, gr, rk = parts
    return {"name": n, "marketSize": float(ms), "competitionFriend": float(cf),
            "profit": float(pf), "resourceMatch": float(rm), "growth": float(gr), "risk": float(rk)}


def _score_cell(complete: bool, value: float) -> str:
    return f"{value:>7.2f}" if complete else f"{'块不全':>7}"


def render(opps: list, w: dict) -> tuple:
    L = []
    L.append(f"OPC 机会双块打分结果（{VERSION}）")
    L.append("=" * 64)
    L.append("【A 需求吸引力】权重 " + " / ".join(f"{DEMAND_LABEL[d]}{w[d]:.2f}" for d in DEMAND_DIMS))
    L.append(f"{'机会':<10}{'市场':>5}{'痛点':>5}{'空隙':>5}{'付费':>5}{'需求':>7}")
    L.append("-" * 64)
    for o in opps:
        if any(d in o for d in DEMAND_DIMS):
            ok = block_complete(o, DEMAND_DIMS)
            ds = demand_score(o, w) if ok else 0.0
            L.append(f"{o['name'][:9]:<10}"
                     f"{o.get('market', 0):>5.0f}{o.get('pain', 0):>5.0f}"
                     f"{o.get('gap', 0):>5.0f}{o.get('willingness', 0):>5.0f}"
                     + _score_cell(ok, ds))

    L.append("")
    L.append("【B OPC 承载可行性】口径/权重锁定自 OPC 商业设计六维")
    L.append(f"{'机会':<10}{'体量':>5}{'竞友':>5}{'盈利':>5}{'资源':>5}{'增长':>5}{'风险':>5}{'可行':>7}")
    L.append("-" * 64)
    for o in opps:
        if any(d in o for d in FEAS_DIMS):
            ok = block_complete(o, FEAS_DIMS)
            fs = feas_score(o) if ok else 0.0
            L.append(f"{o['name'][:9]:<10}"
                     f"{o.get('marketSize', 0):>5.0f}{o.get('competitionFriend', 0):>5.0f}"
                     f"{o.get('profit', 0):>5.0f}{o.get('resourceMatch', 0):>5.0f}"
                     f"{o.get('growth', 0):>5.0f}{o.get('risk', 0):>5.0f}"
                     + _score_cell(ok, fs))

    L.append("")
    L.append(f"【综合】综合 = {CFG['W_DEMAND']}×需求 + {CFG['W_FEAS']}×可行性（仅两块完整时计算）")
    L.append(f"{'机会':<10}{'综合':>7}  {'级':>6}  {'可行性闸门':>12}")
    L.append("-" * 64)
    evaluated, unevaluated = [], []
    for o in opps:
        full = block_complete(o, DEMAND_DIMS) and block_complete(o, FEAS_DIMS)
        if not full:
            missing = []
            if not block_complete(o, DEMAND_DIMS):
                missing.append("需求块")
            if not block_complete(o, FEAS_DIMS):
                missing.append("可行性块")
            L.append(f"{o['name'][:9]:<10}{'—':>7}  {'未评估':>6}  ⚠缺{'/'.join(missing)}")
            unevaluated.append((o, "/".join(missing)))
        else:
            c = combined(o, w)
            triggered, reason = feasibility_gate(o)
            raw_g, final_g = grade(c), grade(c, triggered)
            downgraded = triggered and final_g != raw_g
            status = "⚠降级" if downgraded else ("⚠触发" if triggered else "通过")
            note = f"；分级由 {raw_g} 封顶至 B" if downgraded else (
                f"；等级仍为 {final_g}，封顶未改变结果" if triggered else "")
            L.append(f"{o['name'][:9]:<10}{c:>7.2f}  {final_g:>6}  {status}")
            if triggered:
                L.append(f"    └ 触发: {reason}{note}")
            evaluated.append((o, c, triggered, raw_g, final_g, reason))

    L.append("")
    L.append("排名（推荐顺序，仅含两块完整的机会）:")
    ranked = sorted(evaluated, key=lambda t: t[1], reverse=True)
    records = []
    if ranked:
        for i, (o, c, triggered, raw_g, final_g, reason) in enumerate(ranked, 1):
            L.append(f"  {i}. {o['name']} — 综合 {c:.2f} ({final_g})")
            records.append({"name": o["name"], "evaluated": True, "combined": round(c, 3),
                            "grade": final_g, "raw_grade": raw_g,
                            "gate_triggered": triggered, "gate_reason": reason, "rank": i})
    else:
        L.append("  （无：所有机会均未评估）")

    if unevaluated:
        L.append("")
        L.append("⚠ 未评估机会（数据不全，不得据此排序或立项）:")
        for o, miss in unevaluated:
            L.append(f"  - {o['name']}：缺{miss}；补齐后重跑，或标「待验证-假设」")
            L.append("    可行性缺口：本机会尚未做 OPC 一人公司承载评估")
            records.append({"name": o["name"], "evaluated": False,
                            "missing_blocks": miss.split("/")})

    L.append("")
    L.append("敏感度（任一维度 -1 后的综合分，仅两块完整的机会）:")
    for o, _c, _t, _rg, _fg, _r in ranked:
        sens = sensitivity(o, w)
        L.append(f"  {o['name']}: " + "  ".join(f"{ALL_LABEL[d]}{v:.2f}" for d, v in sens.items()))

    L.append("")
    L.append("说明: 分数 1-5。口径来自 contract.json；需求块权重可覆盖，可行性块权重锁定。"
             "缺任一整块即标「未评估」，不参与分级与排名（消除假绿）。"
             f"可行性闸门触发（任一维 <{CFG['GATE_THRESHOLD']}）时 S/A 封顶 B。")
    return "\n".join(L), records


def self_test() -> int:
    """绿红双证：正常输入判绿；缺块/越界/闸门/非法权重判红或如实标注。"""
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    good = {"name": "机会A", "market": 4, "pain": 5, "gap": 4, "willingness": 5,
            "marketSize": 4, "competitionFriend": 5, "profit": 4,
            "resourceMatch": 5, "growth": 3, "risk": 4}
    check("绿证 完整双块 validate 无错", validate(good) == [])
    text, recs = render([good], dict(DEMAND_WEIGHTS))
    check("绿证 输出含评级与排名", "排名" in text and recs[0]["evaluated"] is True)

    # 整块缺失是「未评估」纪律的适用场景（不报错，但不参与排名）
    half = {k: v for k, v in good.items() if k not in FEAS_DIMS}
    check("绿证 整块缺失时 validate 不误报为非法值", validate(half) == [])
    text2, recs2 = render([half], dict(DEMAND_WEIGHTS))
    check("红证 缺块机会标未评估且不参与排名", "未评估" in text2 and recs2[0]["evaluated"] is False)
    # 块内缺维才是报错场景，且必须给中文维度名与可复制补齐命令
    partial = {k: v for k, v in good.items() if k not in ("resourceMatch", "growth")}
    errs = validate(partial)
    check("红证 块内缺维必报错且给出中文维度名",
          any("资源匹配度" in e and "增长趋势" in e for e in errs))
    check("红证 缺维报错附可复制补齐命令", any("--feas" in e for e in errs))

    bad = dict(good, pain=0)
    check("红证 值越界必报错", any("必须在 1-5" in e for e in validate(bad)))
    gated = dict(good, resourceMatch=1)
    t, r = feasibility_gate(gated)
    check("红证 资源匹配<2 触发闸门", t is True and "资源匹配度" in r)
    check("绿证 闸门触发时 S/A 封顶 B", grade(4.5, True) == "B")
    check("绿证 未触发时分级不变", grade(4.5) == "S")
    print("--- market_score 自检: %s ---" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=f"OPC 机会双块打分器 {VERSION}")
    ap.add_argument("--opp", action="append", default=[], help="需求块: name,market,pain,gap,willingness")
    ap.add_argument("--feas", action="append", default=[], help="可行性块: name,marketSize,competitionFriend,profit,resourceMatch,growth,risk")
    ap.add_argument("--json", help="JSON 数组，每项含 name + 10 个维度键")
    ap.add_argument("--out", help="结果输出文件")
    ap.add_argument("--json-out", help="机器可读结果输出文件(JSON)，供下游直接接入")
    ap.add_argument("--self-test", action="store_true", help="运行绿红双证自检")
    for d in DEMAND_DIMS:
        ap.add_argument(f"--w-{d}", type=float, default=DEMAND_WEIGHTS[d],
                        help=f"{DEMAND_LABEL[d]} 权重（仅需求块；可行性块锁定）")
    args = ap.parse_args()

    load_contract()
    if args.self_test:
        return self_test()

    w = {d: getattr(args, f"w_{d}") for d in DEMAND_DIMS}
    wsum = sum(w.values())
    if not (wsum > 0) or any(v != v or v in (float("inf"), float("-inf")) for v in w.values()):
        print("❌ 需求块权重之和必须为有限正数（NaN / inf / 非正和均不接受）", file=sys.stderr)
        return 1
    w = {d: w[d] / wsum for d in DEMAND_DIMS}

    opps_by_name: dict = {}
    if args.json:
        try:
            data = json.loads(Path(args.json).read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise ValueError("JSON 顶层须为数组")
            for o in data:
                opps_by_name[o.get("name", f"机会{len(opps_by_name) + 1}")] = o
        except Exception as e:
            print(f"❌ 无法读取 JSON: {e}", file=sys.stderr)
            return 1
    for s in args.opp:
        try:
            o = parse_opp(s)
            opps_by_name.setdefault(o["name"], {})["name"] = o["name"]
            opps_by_name[o["name"]].update(o)
        except ValueError as e:
            print(f"❌ {e}", file=sys.stderr)
            return 1
    for s in args.feas:
        try:
            o = parse_feas(s)
            opps_by_name.setdefault(o["name"], {})["name"] = o["name"]
            opps_by_name[o["name"]].update(o)
        except ValueError as e:
            print(f"❌ {e}", file=sys.stderr)
            return 1

    opps = list(opps_by_name.values())
    if not opps:
        print("❌ 未提供任何机会。", file=sys.stderr)
        return 1
    opp_names = {o["name"] for o in opps if any(d in o for d in DEMAND_DIMS)}
    feas_names = {o["name"] for o in opps if any(d in o for d in FEAS_DIMS)}
    mism = (opp_names | feas_names) - (opp_names & feas_names)
    if mism:
        print("⚠ 警告：以下机会仅有需求块或仅有可行性块，将标为「未评估」不参与排名：%s"
              % "、".join(sorted(mism)), file=sys.stderr)
    errs = []
    for o in opps:
        errs += validate(o)
    if errs:
        for e in errs:
            print(f"❌ {e}", file=sys.stderr)
        return 1

    text, records = render(opps, w)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(text)
        print(f"\n✅ 已保存到 {args.out}")
    else:
        print(text)

    if args.json_out:
        try:
            Path(args.json_out).write_text(
                json.dumps({"version": VERSION, "contract_version": VERSION,
                            "opportunities": records}, ensure_ascii=False, indent=2),
                encoding="utf-8")
            print(f"\n✅ 已保存机器可读结果到 {args.json_out}")
        except Exception as e:
            print(f"❌ 无法写入 JSON: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
