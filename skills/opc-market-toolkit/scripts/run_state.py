#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_state.py — OPC 业务运行状态机（零依赖，Python 3.9+，2.0.0）

把 Phase 0–5 的状态落在 STATUS.md 上，不依赖会话记忆；支持崩溃/换会话的断点续跑。
契约：../contract.json 的 status 段。八字段：
  run_id / stage / status / last_completed_stage / next_stage / mode / resume_from / artifacts_manifest
不变量：next_stage == last_completed_stage + 1，否则判红。

命令：
  run_state.py init     --run-id <id> --root <run-dir>
  run_state.py complete --root <run-dir> --stage P1 --artifact <相对路径> [--artifact ...]
  run_state.py return   --root <run-dir> --stage P1 --reason <原因>
  run_state.py status   --root <run-dir>
  run_state.py resume   --root <run-dir>
  run_state.py --self-test

退出码：0 = 成功 / 自检通过；1 = 校验失败；2 = 用法或环境错误。
"""
import argparse
import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

FIELDS = ["run_id", "stage", "status", "last_completed_stage", "next_stage",
          "mode", "resume_from", "artifacts_manifest"]
STATUS_ENUMS = ["completed", "returned", "truncated", "interrupted", "pending"]
MODE_ENUMS = ["active", "degraded"]
STAGES = [f"P{i}" for i in range(6)]
HEADER = "## 机器可读状态"
STATUS_FILE = "STATUS.md"


def status_path(root: Path) -> Path:
    return Path(root) / STATUS_FILE


def render(state: dict, note: str = "") -> str:
    lines = [
        "# STATUS · OPC市场立项团运行",
        "",
        f"本阶段结论：{note or state.get('stage', 'P0')} {state.get('status', 'pending')}。",
        f"关键产物清单：{state.get('artifacts_manifest') or 'none'}",
        f"下一阶段与待办：{('P' + str(state['next_stage'])) if int(state['next_stage']) < 6 else '已完成，进入汇编交付'}。",
        "",
        HEADER,
    ]
    for f in FIELDS:
        lines.append(f"{f}: {state.get(f, 'not_collected')}")
    lines.append(f"updated_at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")
    lines.append("metrics: 阶段 | 状态 | 成员轮数 | 起止时间")
    lines.append(f"metrics: {state.get('stage', 'P0')} | {state.get('status', 'pending')} | 1 | not_collected")
    return "\n".join(lines) + "\n"


def parse(root: Path) -> dict:
    p = status_path(root)
    if not p.is_file():
        raise FileNotFoundError(f"状态文件缺失: {p}")
    txt = p.read_text(encoding="utf-8")
    if HEADER not in txt:
        raise ValueError("STATUS.md 缺「## 机器可读状态」段")
    block = txt.split(HEADER, 1)[1]
    state = {}
    for line in block.splitlines():
        m = re.match(r"^([a-z_]+):\s*(.*)$", line.strip())
        if m and m.group(1) in FIELDS:
            state[m.group(1)] = m.group(2).strip()
    return state


def validate(root: Path, state: dict) -> list:
    """返回错误列表；空 = 通过。字段解析失败落 not_collected，不崩溃、不猜值。"""
    errs = []
    for f in FIELDS:
        if f not in state or not state[f]:
            errs.append(f"缺字段或空值: {f}（按 not_collected 处理）")
            state.setdefault(f, "not_collected")
    try:
        last = int(state["last_completed_stage"])
        nxt = int(state["next_stage"])
    except (ValueError, KeyError):
        return errs + ["阶段序号不可解析"]
    expected = last + 1
    if nxt != expected:
        errs.append(f"不变量破坏: next_stage={nxt}，应为 last_completed_stage + 1 = {expected}")
    if state.get("status") not in STATUS_ENUMS:
        errs.append(f"非法状态: {state.get('status')}")
    if state.get("mode") not in MODE_ENUMS:
        errs.append(f"非法模式: {state.get('mode')}")
    if state.get("stage") not in STAGES and state.get("stage") != "P6":
        errs.append(f"非法阶段: {state.get('stage')}")
    manifest = state.get("artifacts_manifest", "none")
    if manifest and manifest != "none":
        for rel in [x.strip() for x in manifest.split(",") if x.strip()]:
            f = Path(root) / rel
            if not f.is_file() or f.stat().st_size == 0:
                errs.append(f"登记产物缺失或为空: {rel}")
    return errs


def write(root: Path, state: dict, note: str = ""):
    status_path(root).write_text(render(state, note), encoding="utf-8")


def cmd_init(args):
    root = Path(args.root)
    root.mkdir(parents=True, exist_ok=True)
    if status_path(root).is_file():
        print(f"[FAIL] 运行目录已有 STATUS.md，拒绝覆盖: {root}")
        return 1
    state = {"run_id": args.run_id, "stage": "P0", "status": "pending",
             "last_completed_stage": "-1", "next_stage": "0", "mode": "active",
             "resume_from": "P0", "artifacts_manifest": "none"}
    write(root, state, "已建立运行基线")
    errs = validate(root, state)
    print("[OK]   init: STATUS.md 已落盘" if not errs else "[FAIL] init: " + "; ".join(errs))
    return 1 if errs else 0


def cmd_complete(args):
    root = Path(args.root)
    state = parse(root)
    idx = STAGES.index(args.stage) if args.stage in STAGES else -1
    if idx < 0:
        print(f"[FAIL] 非法阶段: {args.stage}")
        return 1
    if idx != int(state["next_stage"]):
        print(f"[FAIL] 禁止跳阶段: 当前 next_stage={state['next_stage']}，请求 {args.stage}")
        return 1
    manifest = state.get("artifacts_manifest", "none")
    arts = [] if manifest in ("none", "", "not_collected") else [a.strip() for a in manifest.split(",") if a.strip()]
    arts += [a.strip() for a in (args.artifact or []) if a.strip()]
    state["last_completed_stage"] = str(idx)
    state["next_stage"] = str(idx + 1)
    state["stage"] = STAGES[min(idx + 1, 5)]
    state["status"] = "completed"
    state["resume_from"] = STAGES[min(idx + 1, 5)]
    state["artifacts_manifest"] = ", ".join(arts) if arts else "none"
    write(root, state, f"{args.stage} 出口 gate 通过")
    errs = validate(root, state)
    if errs:
        print(f"[FAIL] complete {args.stage}: " + "; ".join(errs))
        return 1
    print(f"[OK]   complete {args.stage}: last={idx} next={idx + 1}，产物 {len(arts)} 项")
    return 0


def cmd_return(args):
    root = Path(args.root)
    state = parse(root)
    state["status"] = "returned"
    state["stage"] = args.stage
    state["resume_from"] = args.stage
    write(root, state, f"退回：{args.reason}")
    print(f"[OK]   return {args.stage}: 阶段序号不变，原因={args.reason}")
    return 0


def cmd_status(args):
    root = Path(args.root)
    state = parse(root)
    errs = validate(root, state)
    for f in FIELDS:
        print(f"  {f}: {state.get(f, 'not_collected')}")
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print("[OK]   STATUS 八字段齐全，不变量成立")
    return 0


def cmd_resume(args):
    root = Path(args.root)
    state = parse(root)
    errs = validate(root, state)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print(f"[OK]   断点: {state['resume_from']}（只读 STATUS.md，不依赖会话记忆）")
    return 0


def self_test() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="opc-state-"))
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    try:
        root = tmp / "run-a"
        rc = cmd_init(argparse.Namespace(root=str(root), run_id="20261115-093500-selftest"))
        check("绿证 init 成功", rc == 0)
        s = parse(root)
        check("绿证 初始不变量 next=0 / last=-1", s["next_stage"] == "0" and s["last_completed_stage"] == "-1")
        (root / "p0-task-brief.md").write_text("demo\n", encoding="utf-8")
        check("绿证 complete P0", cmd_complete(argparse.Namespace(root=str(root), stage="P0", artifact=["p0-task-brief.md"])) == 0)
        s = parse(root)
        check("绿证 不变量 next == last_completed_stage + 1", int(s["next_stage"]) == int(s["last_completed_stage"]) + 1)
        (root / "p1-evidence-chassis.md").write_text("demo\n", encoding="utf-8")
        check("绿证 complete P1", cmd_complete(argparse.Namespace(root=str(root), stage="P1", artifact=["p1-evidence-chassis.md"])) == 0)
        check("绿证 status 通过", cmd_status(argparse.Namespace(root=str(root))) == 0)
        check("绿证 resume 通过", cmd_resume(argparse.Namespace(root=str(root))) == 0)

        # 红证 1：篡改不变量
        s = parse(root)
        s["next_stage"] = "9"
        write(root, s)
        errs = validate(root, parse(root))
        check("红证 篡改 next_stage 必判红", any("不变量破坏" in e for e in errs))

        # 红证 2：STATUS.md 直接缺一行字段（模拟人为破坏）
        s = parse(root)
        s["next_stage"] = "2"
        write(root, s)
        txt = status_path(root).read_text(encoding="utf-8")
        txt = "\n".join(line for line in txt.splitlines() if not line.startswith("mode:")) + "\n"
        status_path(root).write_text(txt, encoding="utf-8")
        errs = validate(root, parse(root))
        check("红证 缺字段必判红", any("缺字段" in e for e in errs))

        # 红证 3：跳阶段
        s = parse(root)
        s["mode"] = "active"
        write(root, s)
        rc = cmd_complete(argparse.Namespace(root=str(root), stage="P3", artifact=[]))
        check("红证 跳阶段必拦截", rc == 1)

        # 还原回绿
        s = parse(root)
        s["mode"] = "active"
        write(root, s)
        check("回绿 还原后 status 再次通过", cmd_status(argparse.Namespace(root=str(root))) == 0)

        # 红证 4：登记产物不存在
        s = parse(root)
        s["artifacts_manifest"] = "p0-task-brief.md, ghost.md"
        write(root, s)
        errs = validate(root, parse(root))
        check("红证 登记产物缺失必判红", any("登记产物缺失" in e for e in errs))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("--- run_state 自检: %s ---" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="OPC 运行状态机 2.0.0")
    ap.add_argument("--self-test", action="store_true", help="运行绿红双证自检")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("init")
    p.add_argument("--run-id", required=True)
    p.add_argument("--root", required=True)
    p = sub.add_parser("complete")
    p.add_argument("--root", required=True)
    p.add_argument("--stage", required=True)
    p.add_argument("--artifact", action="append", default=[])
    p = sub.add_parser("return")
    p.add_argument("--root", required=True)
    p.add_argument("--stage", required=True)
    p.add_argument("--reason", default="未说明")
    p = sub.add_parser("status")
    p.add_argument("--root", required=True)
    p = sub.add_parser("resume")
    p.add_argument("--root", required=True)
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    handlers = {"init": cmd_init, "complete": cmd_complete, "return": cmd_return,
                "status": cmd_status, "resume": cmd_resume}
    if not args.cmd:
        ap.print_help()
        return 2
    try:
        return handlers[args.cmd](args)
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"[FAIL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
