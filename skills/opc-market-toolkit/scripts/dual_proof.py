#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dual_proof.py — 契约门禁绿红双证（零依赖，Python 3.9+，2.0.0）

每条判据必须能判绿也能判红：好输入应过、坏输入应拦。本脚本调用
validate_contract.py 的**真实 run_checks()**（不自写重实现副本），
在临时隔离副本上注入已知缺陷，断言对应判据出现 FAIL；还原后必须回绿。

红证同时防「假绿」（缺陷注入后仍全绿）与「假红」（无缺陷时误判红）。
退出码：0 = 双证通过；1 = 任一断言失败；2 = 环境错误。
"""
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLKIT = HERE.parent
PKG = TOOLKIT.parent.parent


def load_gate():
    spec = importlib.util.spec_from_file_location("opc_validate_contract", HERE / "validate_contract.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fresh(tmp: Path, tag: str) -> Path:
    pkg = tmp / tag / PKG.name
    shutil.copytree(PKG, pkg, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
    return pkg / "skills" / "opc-market-toolkit"


def fails(gate, root: Path) -> list:
    return [name for name, errs in gate.run_checks(root).items() if errs]


def main() -> int:
    gate = load_gate()
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    tmp = Path(tempfile.mkdtemp(prefix="opc-dual-"))
    try:
        base = fresh(tmp, "green")
        check("绿证 原样副本全判据通过", fails(gate, base) == [])

        scenarios = []

        # R1 权重漂移 -> scoring
        def m1(root):
            p = root / "contract.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["scoring"]["demand_dims"][0]["weight"] = 0.99
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        scenarios.append(("权重漂移", m1, "scoring"))

        # R2 模板缺失 -> templates
        def m2(root):
            (root / "templates" / "assumption-gap-register.md").unlink()
        scenarios.append(("模板缺失", m2, "templates"))

        # R3 阶段删减 -> phases
        def m3(root):
            p = root / "contract.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["phases"] = d["phases"][:-1]
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        scenarios.append(("阶段删减", m3, "phases"))

        # R4 版本漂移 -> version
        def m4(root):
            p = root.parent.parent / ".codebuddy-plugin" / "plugin.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["version"] = "0.0.1"
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        scenarios.append(("版本漂移", m4, "version"))

        # R5 规则编号重复 -> rules
        def m5(root):
            p = root / "contract.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["rules_registry"][1]["id"] = "R-001"
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        scenarios.append(("规则编号重复", m5, "rules"))

        # R6 术语删除 -> terminology
        def m6(root):
            p = root / "references" / "opc-terminology.md"
            p.write_text(p.read_text(encoding="utf-8").replace("可行性闸门", "硬筛"), encoding="utf-8")
        scenarios.append(("术语被删", m6, "terminology"))

        # R7 死链注入 -> deadlinks
        def m7(root):
            p = root / "references" / "opc-terminology.md"
            p.write_text(p.read_text(encoding="utf-8") + "\n\n`templates/ghost-template.md`\n", encoding="utf-8")
        scenarios.append(("死链注入", m7, "deadlinks"))

        # R8 状态机实现破坏 -> status
        def m8(root):
            p = root / "scripts" / "run_state.py"
            p.write_text(p.read_text(encoding="utf-8").replace("last_completed_stage + 1", "last_completed_stage + 0"), encoding="utf-8")
        scenarios.append(("状态机不变量被改", m8, "status"))

        # R9–R12：2.0.0 扩展契约的变异自证
        def m9(root):
            (root / "references" / "opc-downstream-handoff.md").unlink()
        scenarios.append(("下游契约文献被删", m9, "extension_contracts"))

        def m10(root):
            p = root / "contract.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["platform"]["category_id_count"] = 15
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        scenarios.append(("平台分类枚举被篡改", m10, "extension_contracts"))

        def m11(root):
            (root / "scripts" / "evidence_probe.py").unlink()
        scenarios.append(("证据反查脚本被删", m11, "probe_scripts"))

        def m12(root):
            (root / "examples" / "real-data-template.csv").unlink()
        scenarios.append(("真实数据模板被删", m12, "extension_contracts"))

        for i, (label, mutate, expect) in enumerate(scenarios, 1):
            root = fresh(tmp, f"red{i}")
            mutate(root)
            bad = fails(gate, root)
            check(f"红证 R{i} {label} → {expect} 判红", expect in bad)

        # 还原回绿（重新取一份干净副本）
        restored = fresh(tmp, "restored")
        check("回绿 还原后全判据再次通过", fails(gate, restored) == [])
        print(f"--- 绿证 1 / 红证 {len(scenarios)} / 回绿 1 ---")
    except Exception as e:
        print(f"[FAIL] 双证执行异常: {type(e).__name__}: {e}")
        ok = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("=== dual_proof: %s ===" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
