#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_contract.py — 契约 ↔ 实现 对账门禁（零依赖，Python 3.9+，2.0.0）

contract.json 是 OPC市场立项团的机器可读单一真源。本脚本检查：
  version / scoring / phases / templates / status / terminology / rules / deadlinks / placeholders

退出码：0 = 全过；1 = 有 FAIL；2 = 用法或环境错误。
输出：[OK] / [FAIL] 纯文本，供 dual_proof.py 与上层门禁消费。

「没有检查项的借鉴，是许愿不是吸收」——新增字段/维度/阶段须先在契约登记，
并由本脚本或上层门禁补一条判据（rules_registry 续号），否则不得进入交付包。
"""
import ast
import json
import re
import sys
from pathlib import Path

TOOLKIT = Path(__file__).resolve().parent.parent
PKG = TOOLKIT.parent.parent
CONTRACT_NAME = "contract.json"
LINK_RE = re.compile(r"`((?:references|templates|scripts|examples)/[^`]+|\.\./[^`]+)`")


def load_contract(root: Path):
    p = root / CONTRACT_NAME
    if not p.is_file():
        raise FileNotFoundError(f"契约文件缺失: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def _consts_from(py_path: Path) -> dict:
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                out[node.targets[0].id] = ast.literal_eval(node.value)
            except Exception:
                pass
    return out


def check_version(root: Path, c: dict):
    v = c["contract_version"]
    errs = []
    pkg = root.parent.parent
    pj = pkg / ".codebuddy-plugin" / "plugin.json"
    try:
        if json.loads(pj.read_text(encoding="utf-8")).get("version") != v:
            errs.append(f"plugin.json version != {v}")
    except Exception as e:
        errs.append(f"plugin.json 不可读: {e}")
    for rel in ["README.md", "UPGRADE.md", "skills/opc-market-toolkit/SKILL.md",
                "skills/opc-market-toolkit/scripts/market_score.py"]:
        p = pkg / rel
        if not p.is_file() or v not in p.read_text(encoding="utf-8"):
            errs.append(f"缺版本标记 {v}: {rel}")
    return errs


def check_scoring(root: Path, c: dict):
    errs = []
    py = root / "scripts" / "market_score.py"
    if not py.is_file():
        return ["market_score.py 缺失"]
    src = py.read_text(encoding="utf-8")
    consts = _consts_from(py)
    s = c["scoring"]
    dw = {d["key"]: d["weight"] for d in s["demand_dims"]}
    fw = {d["key"]: d["weight"] for d in s["feas_dims"]}
    if consts.get("DEMAND_WEIGHTS") != dw:
        errs.append(f"需求权重与契约不一致: 脚本={consts.get('DEMAND_WEIGHTS')} 契约={dw}")
    if consts.get("FEAS_WEIGHTS") != fw:
        errs.append(f"可行性权重与契约不一致: 脚本={consts.get('FEAS_WEIGHTS')} 契约={fw}")
    if consts.get("DEMAND_DIMS") != list(dw):
        errs.append("需求维度顺序/键与契约不一致")
    if consts.get("FEAS_DIMS") != list(fw):
        errs.append("可行性维度顺序/键与契约不一致")
    bw = s["block_weights"]
    if consts.get("W_DEMAND") != bw["demand"] or consts.get("W_FEAS") != bw["feas"]:
        errs.append("分块权重与契约不一致")
    cut = {g["key"]: g["min"] for g in s["grades"] if g["key"] != "C"}
    if consts.get("GRADE_CUTOFFS") != cut:
        errs.append(f"分级阈值与契约不一致: 脚本={consts.get('GRADE_CUTOFFS')} 契约={cut}")
    gate = s["gate"]
    if consts.get("GATE_THRESHOLD") != gate["threshold"]:
        errs.append("闸门阈值与契约不一致")
    if consts.get("GATE_TRIGGER_DIMS") != gate["trigger_dims"]:
        errs.append("闸门触发维度与契约不一致")
    if "未评估" not in src or "不参与分级" not in src:
        errs.append("未评估纪律（消除假绿）未在脚本中体现")
    if "补齐命令" not in src:
        errs.append("维度缺失友好报错（R-007 配套）未实现")
    if "load_contract" not in src or "contract.json" not in src:
        errs.append("打分器未从契约读取口径")
    return errs


def check_phases(root: Path, c: dict):
    errs = []
    ps = c.get("phases", [])
    if len(ps) != 6:
        errs.append(f"阶段数应为 6，实际 {len(ps)}")
    for i, p in enumerate(ps):
        if p.get("id") != f"P{i}":
            errs.append(f"阶段 id 序列异常: {p.get('id')} @ {i}")
        for k in ("name", "owner", "exit_gate"):
            if not p.get(k):
                errs.append(f"{p.get('id')} 缺 {k}")
        if not p.get("input") or not p.get("output"):
            errs.append(f"{p.get('id')} 缺 input/output")
    doc = root / "references" / "opc-flow-phase.md"
    if not doc.is_file():
        errs.append("opc-flow-phase.md 缺失")
    elif "出口 gate" not in doc.read_text(encoding="utf-8"):
        errs.append("阶段真源缺「出口 gate」")
    return errs


def check_templates(root: Path, c: dict):
    errs = []
    for t in c.get("templates", []):
        p = root / t["file"]
        if not p.is_file():
            errs.append(f"模板缺失: {t['file']}")
            continue
        txt = p.read_text(encoding="utf-8")
        for sec in t.get("required_sections", []):
            if sec not in txt:
                errs.append(f"模板 {t['file']} 缺必填字段/章节: {sec}")
    return errs


def check_status(root: Path, c: dict):
    errs = []
    py = root / "scripts" / "run_state.py"
    if not py.is_file():
        return ["run_state.py 缺失"]
    src = py.read_text(encoding="utf-8")
    for f in c["status"]["fields"]:
        if f'"{f}"' not in src and f"'{f}'" not in src:
            errs.append(f"状态字段未实现: {f}")
    if "last_completed_stage + 1" not in src:
        errs.append("状态机不变量 next_stage == last_completed_stage + 1 未实现")
    doc = root / "references" / "opc-run-status.md"
    if not doc.is_file() or "断点" not in doc.read_text(encoding="utf-8"):
        errs.append("状态机文档缺失或缺断点续跑说明")
    return errs


def check_terminology(root: Path, c: dict):
    p = root / "references" / "opc-terminology.md"
    if not p.is_file():
        return ["opc-terminology.md 缺失"]
    txt = p.read_text(encoding="utf-8")
    errs = [f"术语未登记: {t['term']}" for t in c.get("terminology", []) if t["term"] not in txt]
    if "只增不删" not in txt:
        errs.append("术语表缺「只增不删」纪律")
    return errs


def check_rules(root: Path, c: dict):
    errs, ids = [], set()
    for r in c.get("rules_registry", []):
        rid = r.get("id")
        if not rid or not re.fullmatch(r"R-\d{3}", rid) or rid in ids:
            errs.append(f"规则编号异常或重复: {rid}")
        ids.add(rid)
        for k in ("rule", "check", "replay"):
            if not r.get(k):
                errs.append(f"{rid} 缺 {k}")
    if len(ids) < 10:
        errs.append(f"规则登记不足 10 条，实际 {len(ids)}")
    return errs


def check_placeholders(root: Path, c: dict):
    readme = root.parent.parent / "README.md"
    if not readme.is_file():
        return ["README.md 缺失"]
    txt = readme.read_text(encoding="utf-8")
    return [f"占位符未登记: {p['name']}" for p in c.get("placeholders", []) if p["name"] not in txt]


def check_deadlinks(root: Path, c: dict):
    """死链扫描 + 精确豁免登记。豁免必须写 reason 且被吸收登记文献收录，防止静默放行。"""
    import fnmatch
    errs = []
    exempts = c.get("deadlink_exempt", [])
    register = root / "references" / "opc-asset-register.md"
    reg_txt = register.read_text(encoding="utf-8") if register.is_file() else ""
    for e in exempts:
        if not e.get("reason"):
            errs.append(f"豁免项缺理由: {e.get('path')}")
        if e.get("path") and e["path"] not in reg_txt:
            errs.append(f"豁免项未在吸收登记文献登记: {e.get('path')}")
    used = set()
    for sub in ("references", "templates", "examples"):
        for p in sorted((root / sub).glob("*.md")):
            doc_rel = f"{sub}/{p.name}"
            if doc_rel == "references/opc-asset-register.md":
                continue  # 豁免登记表是清单本身，不计入命中，避免自证
            for m in LINK_RE.finditer(p.read_text(encoding="utf-8")):
                rel = m.group(1).strip()
                lookup = rel[3:] if rel.startswith("../") else rel
                hit = next((e for e in exempts
                            if e.get("file") in ("*", doc_rel)
                            and (fnmatch.fnmatch(lookup, e.get("path", "")) or lookup == e.get("path"))), None)
                if hit:
                    used.add(hit["path"])
                    continue
                target = (root / lookup).resolve()
                ok = target.is_dir() if rel.endswith("/") else target.exists()
                if not ok:
                    errs.append(f"死链 {doc_rel} -> {rel}")
    for e in exempts:
        if e["path"] not in used:
            errs.append(f"豁免项未被任何引用命中（可能已失效，应清理）: {e['path']}")
    return errs


def check_extension_contracts(root: Path, c: dict):
    """2.0.0：下游交接 / 平台合规 / 验证规程三段扩展契约与落点一致性。"""
    errs = []
    ds = c.get("downstream", {})
    if ds.get("mode") != "contract-level" or ds.get("not_real_integration") is not True:
        errs.append("下游契约必须标注 contract-level 且 not_real_integration=true")
    doc = root / "references" / "opc-downstream-handoff.md"
    if not doc.is_file():
        errs.append("opc-downstream-handoff.md 缺失")
    else:
        txt = doc.read_text(encoding="utf-8")
        for f in ds.get("required_fields", []):
            if f not in txt:
                errs.append(f"下游契约文档缺 7 字段: {f}")
        for f in ds.get("extended_fields", []):
            if f not in txt:
                errs.append(f"下游契约文档缺扩展字段: {f}")
        if "口径差异" not in txt or "真机" not in txt:
            errs.append("下游契约文档缺口径差异登记或非真机声明")
    if not (root / ds.get("adapter", "")).is_file():
        errs.append("下游适配器脚本缺失")
    sample = root / "examples" / "handoff-canvas-sample.json"
    if not sample.is_file():
        errs.append("交接物形态样例缺失")
    else:
        try:
            d = json.loads(sample.read_text(encoding="utf-8"))
            for f in ds.get("required_fields", []):
                if f not in d.get("business_model_canvas", {}):
                    errs.append(f"交接物样例缺字段: {f}")
            if "非真机" not in str(d.get("_note", "")) and "演示" not in str(d.get("_note", "")):
                errs.append("交接物样例缺演示/非真机标注")
        except Exception as e:
            errs.append(f"交接物样例非法: {e}")

    pf = c.get("platform", {})
    if pf.get("json_schema_available") is not False:
        errs.append("平台契约须如实登记 json_schema_available=false")
    if pf.get("category_id_count") != 12 or pf.get("tags_count") != 3 or pf.get("quick_prompts_count") != 3:
        errs.append("平台契约计数与官方规范不一致")
    if pf.get("default_init_prompt_level") != "error":
        errs.append("本包收紧项 defaultInitPrompt=error 未登记")
    if not (root / pf.get("validator", "")).is_file():
        errs.append("平台合规机检脚本缺失")
    pdoc = root / "references" / "opc-platform-compliance.md"
    if not pdoc.is_file() or "12 类" not in pdoc.read_text(encoding="utf-8"):
        errs.append("平台合规快照缺失或分类枚举口径不一致")

    vf = c.get("verification", {})
    for key in ("evidence_probe", "threshold_analysis", "real_data_template"):
        if not (root / vf.get(key, "")).is_file():
            errs.append(f"验证组件缺失: {vf.get(key)}")
    if vf.get("synthetic_label_required") is not True:
        errs.append("合成数据标注要求未登记")
    vdoc = root / "references" / "opc-verification-protocol.md"
    if not vdoc.is_file():
        errs.append("验证规程缺失")
    else:
        txt = vdoc.read_text(encoding="utf-8")
        for tier in vf.get("three_tiers", []):
            if tier not in txt:
                errs.append(f"验证规程缺三档标注: {tier}")
    return errs


def check_probe_scripts(root: Path, c: dict):
    """2.0.0：四个扩展脚本均可自检且已串入端到端样例，防止只落地不接线。"""
    errs = []
    scripts = ["scripts/validate_platform.py", "scripts/downstream_handoff.py",
               "scripts/evidence_probe.py", "scripts/threshold_sensitivity.py"]
    for rel in scripts:
        p = root / rel
        if not p.is_file():
            errs.append(f"扩展脚本缺失: {rel}")
            continue
        txt = p.read_text(encoding="utf-8")
        if "--self-test" not in txt or "[FAIL]" not in txt:
            errs.append(f"扩展脚本缺自检能力: {rel}")
    e2e = root / "examples" / "run_e2e.py"
    if not e2e.is_file():
        errs.append("端到端样例缺失")
    else:
        txt = e2e.read_text(encoding="utf-8")
        for token in ("evidence_probe.py", "downstream_handoff.py",
                      "threshold_sensitivity.py", "validate_platform.py"):
            if token not in txt:
                errs.append(f"端到端样例未接入: {token}")
    return errs


CHECKS = [
    ("version", check_version),
    ("extension_contracts", check_extension_contracts),
    ("probe_scripts", check_probe_scripts),
    ("scoring", check_scoring),
    ("phases", check_phases),
    ("templates", check_templates),
    ("status", check_status),
    ("terminology", check_terminology),
    ("rules", check_rules),
    ("placeholders", check_placeholders),
    ("deadlinks", check_deadlinks),
]


def run_checks(root: Path = TOOLKIT) -> dict:
    """返回 {name: [错误...]}，空列表表示通过。供 dual_proof.py 调用真实门禁函数。"""
    root = Path(root)
    try:
        c = load_contract(root)
    except Exception as e:
        return {"_load": [str(e)]}
    return {name: fn(root, c) for name, fn in CHECKS}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]).resolve() if argv else TOOLKIT
    print(f"=== OPC 契约对账门禁 (root={root}) ===")
    results = run_checks(root)
    failed = 0
    for name, errs in results.items():
        if errs:
            failed += 1
            print(f"[FAIL] {name}:")
            for e in errs:
                print(f"       - {e}")
        else:
            print(f"[OK]   {name}")
    print(f"--- 判据 {len(results)} 项，通过 {len(results) - failed}，失败 {failed} ---")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
