#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_e2e.py — 离线端到端链路自检（零依赖，Python 3.9+，2.0.0）

在临时目录模拟一次完整业务运行，逐阶段验证：
  P0 建 run 目录与 STATUS → P1…P4 产物先落盘再进下一阶段（run_state.complete 守 gate）
  → P1 证据结构探针（来源标注）→ P4 实跑 market_score.py
  → P5 汇编报告、假设缺口总表、立项建议卡交接物、阈值敏感性读数
  → 平台合规机检（对真实包）→ 状态机不变量复核

**不是真实多智能体运行时联调**，也不证明下游包可接手。
数据为虚构演示数据，仅用于链路验证，不作为市场结论。
退出码：0 = 全过；1 = 有 FAIL；2 = 环境错误。
"""
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLKIT = HERE.parent
PKG = TOOLKIT.parent.parent
SCRIPTS = TOOLKIT / "scripts"
TEMPLATES = TOOLKIT / "templates"


def run(cmd):
    return subprocess.run([str(x) for x in cmd], capture_output=True, text=True, timeout=120)


def main() -> int:
    ok = True

    def check(label, cond, detail=""):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label + (f" — {detail}" if detail and not cond else ""))
        ok = ok and cond

    tmp = Path(tempfile.mkdtemp(prefix="opc-e2e-"))
    try:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-e2e"
        root = tmp / "opc-runs" / run_id
        root.mkdir(parents=True, exist_ok=True)
        state_py = SCRIPTS / "run_state.py"
        score_py = SCRIPTS / "market_score.py"

        r = run([sys.executable, state_py, "init", "--run-id", run_id, "--root", root])
        check("P0 建立运行目录与 STATUS", r.returncode == 0, r.stderr.strip())

        expected = json.loads((HERE / "expected-result.json").read_text(encoding="utf-8"))
        phases = [
            ("P0", "p0-task-brief.md", "# 分析任务书\n\n方向：演示方向（虚构）｜范围：链路自检｜Workflow A｜路由: 规则④ → 默认 A\n"),
            ("P1", "p1-evidence-chassis.md",
             "# 证据底盘\n\n资产核对：本样例不使用私有资产，全部条目标注为演示。整体置信度：低。\n\n"
             "| 证据编号 | 来源 / 标题 | 一句话要点 |\n|---|---|---|\n"
             "| [E1] | 会话资料：p0-task-brief.md（本次运行产物） | 演示条目，来源为本次运行产出 |\n"
             "| [E2] | 方法论要点（包内标尺） | 方法论依据，标题型来源 |\n"
             "| [E3] | 未找到 | 外部资产未连接，按未找到计数 |\n"),
            ("P2", "p2-user-persona.md", "# 目标用户画像\n\n人群名称：演示人群（虚构）｜需求刚性：Want｜证据来源：推断\n我的结论：仅用于链路验证。\n"),
            ("P3", "p3-pain-matrix.md", "# 痛点分级矩阵\n\n验证状态：待验证-假设｜伪需求判定：未判定\n我的结论：仅用于链路验证。\n"),
            ("P4", "p4-opportunity-scorecard.md", "# 机会打分卡\n\n需求吸引力与可行性六维见 p4-score-output.txt。闸门结论见输出。\n我的结论：仅用于链路验证。\n"),
        ]
        (root / "p3-competition-map.md").write_text(
            "# 竞品地图\n\n对手类型：演示（虚构）｜空白：未验证\n我的结论：仅用于链路验证。\n", encoding="utf-8")

        for stage, artifact, body in phases:
            (root / artifact).write_text(body, encoding="utf-8")
            arts = [artifact]
            if stage == "P3":
                arts.append("p3-competition-map.md")
            if stage == "P1":
                r = run([sys.executable, SCRIPTS / "evidence_probe.py",
                         "--chassis", root / artifact,
                         "--out", root / "p1-evidence-probe.json"])
                check("P1 证据结构探针（来源标注）", r.returncode == 0, r.stdout[-400:])
                arts.append("p1-evidence-probe.json")
            if stage == "P4":
                r = run([sys.executable, score_py, "--json", HERE / "opportunities.json",
                         "--out", root / "p4-score-output.txt",
                         "--json-out", root / "p4-score-result.json"])
                check("P4 打分器实跑 exit 0", r.returncode == 0, r.stderr.strip()[:300])
                arts += ["p4-score-output.txt", "p4-score-result.json"]
            cmd = [sys.executable, state_py, "complete", "--root", root, "--stage", stage]
            for a in arts:
                cmd += ["--artifact", a]
            r = run(cmd)
            check(f"{stage} 出口 gate 通过（产物先落盘）", r.returncode == 0, r.stdout.strip() + r.stderr.strip())

        result = json.loads((root / "p4-score-result.json").read_text(encoding="utf-8"))
        recs = result["opportunities"]
        evaluated = [x for x in recs if x.get("evaluated")]
        unevaluated = [x["name"] for x in recs if not x.get("evaluated")]
        check("边界 缺块机会标未评估不排名", unevaluated == expected["unevaluated"], str(unevaluated))
        check("边界 已评估机会数正确", len(evaluated) == expected["evaluated"], str(len(evaluated)))
        check("排序 首选与期望一致", evaluated and evaluated[0]["name"] == expected["ranked_first"], str([x["name"] for x in evaluated]))
        check("闸门 触发项与期望一致", [x["name"] for x in recs if x.get("gate_triggered")] == expected["gate_triggered"])
        probe = json.loads((root / "p1-evidence-probe.json").read_text(encoding="utf-8"))
        check("证据 结构读数连续且来源齐全", probe["continuous"] and probe["sourced"] == 2
              and probe["source_missing_count"] == 0 and probe["not_found_or_assumption"] == 1, str(probe)[:300])

        # P5 汇编
        report = (TEMPLATES / "report-template.md").read_text(encoding="utf-8")
        (root / "市场需求与机会分析报告.md").write_text(
            report + "\n\n---\n> 本文件为离线链路自检生成的骨架，数据为虚构演示数据，不构成市场结论。\n", encoding="utf-8")
        register = (TEMPLATES / "assumption-gap-register.md").read_text(encoding="utf-8")
        (root / "假设与缺口总表.md").write_text(register + "\n\n> H1：全部演示假设；G1：无真实私有资产；整体置信度：低。\n", encoding="utf-8")

        # P5 下游交接物（契约级，动态构造以保证与打分结果一致）
        fields = ["目标客户", "核心痛点", "交付物", "收入模式", "主要成本", "你的不可替代点", "最大风险"]
        top = next(x for x in evaluated if x.get("rank") == 1)
        canvas = {
            "source_run_id": run_id,
            "recommended_opportunity": {"name": top["name"], "grade": top["grade"],
                                        "score_source": "p4-score-result.json"},
            "business_model_canvas": {f: f"演示-{f}" for f in fields},
            "extended_canvas": {"定价与结构": "演示-定价", "关键动作": "演示-动作"},
            "validation_7d": {"动作": "演示", "成功标准": "演示", "失败信号": "演示", "转向": "演示"},
            "evidence_refs": ["[E1]"], "assumptions": ["H1"],
            "field_mapping": {f: {"source": "p2-user-persona.md", "section": "1"} for f in fields},
            "disclaimer": "本交接物为契约级产物，需下游包安装后实测接手；生成 JSON 不等于端到端打通。",
        }
        canvas_path = root / "p5-handoff-canvas.json"
        canvas_path.write_text(json.dumps(canvas, ensure_ascii=False, indent=2), encoding="utf-8")
        r = run([sys.executable, SCRIPTS / "downstream_handoff.py",
                 "--score", root / "p4-score-result.json", "--canvas", canvas_path,
                 "--out", root / "p5-handoff.json"])
        check("P5 立项建议卡交接物（契约级）", r.returncode == 0, r.stdout[-400:] + r.stderr[-200:])
        if (root / "p5-handoff.json").is_file():
            hand = json.loads((root / "p5-handoff.json").read_text(encoding="utf-8"))
            check("交接物 标注 contract-level 且含未评估清单",
                  hand["validation_mode"] == "contract-level" and hand["unevaluated_opportunities"] == unevaluated)

        r = run([sys.executable, SCRIPTS / "threshold_sensitivity.py", "--out", root / "p5-threshold.json"])
        check("P5 阈值敏感性读数（合成数据）", r.returncode == 0, r.stdout[-300:])
        if (root / "p5-threshold.json").is_file():
            thr = json.loads((root / "p5-threshold.json").read_text(encoding="utf-8"))
            check("阈值读数 显式标注 synthetic", thr.get("synthetic") is True)

        p5_arts = ["市场需求与机会分析报告.md", "假设与缺口总表.md",
                   "p5-handoff.json", "p5-threshold.json"]
        cmd = [sys.executable, state_py, "complete", "--root", root, "--stage", "P5"]
        for a in p5_arts:
            cmd += ["--artifact", a]
        r = run(cmd)
        check("P5 出口 gate 通过（证据闸门 + 免责声明）", r.returncode == 0, r.stdout.strip() + r.stderr.strip())

        missing = [a for a in expected["expected_artifacts"] if not (root / a).is_file() or (root / a).stat().st_size == 0]
        check("产物清单齐全且非空", not missing, str(missing))
        r = run([sys.executable, state_py, "status", "--root", root])
        check("状态机不变量复核通过", r.returncode == 0, r.stdout.strip()[-200:])

        # 平台合规机检（对真实包，内嵌规则）
        r = run([sys.executable, SCRIPTS / "validate_platform.py", "--pkg", PKG])
        check("平台合规机检（内嵌规则）", r.returncode == 0, r.stdout[-500:])

        # 负向：跳阶段必须被拦截
        r = run([sys.executable, state_py, "complete", "--root", root, "--stage", "P2"])
        check("红证 跳阶段被拦截", r.returncode == 1 and "禁止跳阶段" in r.stdout)
        print(f"--- 产物 {len(expected['expected_artifacts'])} 项 / 临时目录 {root} ---")
    except Exception as e:
        print(f"[FAIL] 端到端自检异常: {type(e).__name__}: {e}")
        ok = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("=== run_e2e: %s ===" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
