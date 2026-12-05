#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_platform.py — 平台结构合规机检（零依赖，Python 3.9+，2.0.0）

依据：平台官方字段规范（expert-manager 内置）、SKILL.md 官方文档、平台官方校验器。
本脚本内嵌字段规则（跨机可用），并支持 --validator 在隔离副本上调用平台官方校验器。
本包额外收紧：defaultInitPrompt 与 quickPrompts[0] 一致按 error（平台仅 warning）。

退出码：0 = 通过；1 = 有 FAIL；2 = 环境错误。
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLKIT = HERE.parent
PKG = TOOLKIT.parent.parent

CATEGORY_IDS = {
    "01-ProductDesign", "02-Engineering", "03-GameSpatial", "04-DataAI",
    "05-MarketingGrowth", "06-ContentCreative", "07-SalesCommerce",
    "08-FinanceInvestment", "09-OperationsHR", "10-ProjectQuality",
    "11-SecurityCompliance", "12-IndustryConsultant",
}
BASE_FIELDS = ["name", "version", "description"]
LOCALIZED = ["displayName", "profession", "displayDescription", "defaultInitPrompt"]
FRONTMATTER_BLOCK = re.compile(r"^---\n(.*?)\n---", re.S)


def _fm(path: Path) -> dict:
    m = FRONTMATTER_BLOCK.match(path.read_text(encoding="utf-8"))
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.strip().startswith("#"):
            k, _, v = line.partition(":")
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def run_checks(pkg: Path = PKG) -> list:
    """返回错误列表；空 = 通过。供门禁与绿红双证调用真实函数。"""
    pkg = Path(pkg)
    errs = []
    pj_path = pkg / ".codebuddy-plugin" / "plugin.json"
    if not pj_path.is_file():
        return [".codebuddy-plugin/plugin.json 缺失"]
    try:
        pj = json.loads(pj_path.read_text(encoding="utf-8"))
    except Exception as e:
        return [f"plugin.json 非法 JSON: {e}"]

    for f in BASE_FIELDS:
        if not pj.get(f):
            errs.append(f"缺基础字段: {f}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", str(pj.get("name", ""))):
        errs.append("name 非 kebab-case")
    if pj.get("expertType") not in ("agent", "team"):
        errs.append("expertType 非法")
    if pj.get("plugin") != pj.get("name"):
        errs.append("plugin != name")
    for f in LOCALIZED:
        v = pj.get(f)
        if not isinstance(v, dict) or not v.get("en") or not v.get("zh"):
            errs.append(f"展示字段 {f} 缺 en/zh")
    if pj.get("profession") != pj.get("displayName"):
        errs.append("Team profession != displayName")
    if pj.get("categoryId") not in CATEGORY_IDS:
        errs.append(f"categoryId 不在 12 类枚举: {pj.get('categoryId')}")
    if len(pj.get("tags", [])) != 3:
        errs.append(f"tags 应恰 3 个，实际 {len(pj.get('tags', []))}")
    qp = pj.get("quickPrompts", [])
    if len(qp) != 3:
        errs.append(f"quickPrompts 应恰 3 个，实际 {len(qp)}")
    if qp and pj.get("defaultInitPrompt") != qp[0]:
        errs.append("defaultInitPrompt != quickPrompts[0]（本包收紧为 error）")

    an = pj.get("agentName", "")
    if not an or an in ("team-lead", "lead", "agent"):
        errs.append(f"agentName 泛化或缺失: {an}")
    elif not (pkg / "agents" / f"{an}.md").is_file():
        errs.append(f"agentName 无对应角色卡: {an}")
    ti = pj.get("teamInfo", {})
    if not isinstance(ti, dict) or not ti.get("leadAgent") or not isinstance(ti.get("memberAgents"), list):
        errs.append("teamInfo 结构不完整")
    elif ti["leadAgent"] in ti["memberAgents"]:
        errs.append("teamInfo.memberAgents 不应含主理人")
    members = pj.get("members", [])
    if not any(m.get("role") == "lead" for m in members if isinstance(m, dict)):
        errs.append("members[] 缺 role=lead")

    for rel in pj.get("agents", []):
        if not (pkg / rel.lstrip("./")).is_file():
            errs.append(f"agents 路径缺失: {rel}")
    for rel in pj.get("skills", []):
        if not (pkg / rel.lstrip("./") / "SKILL.md").is_file():
            errs.append(f"skills 缺 SKILL.md: {rel}")

    st = pkg / "settings.json"
    if not st.is_file():
        errs.append("settings.json 缺失")
    else:
        try:
            if json.loads(st.read_text(encoding="utf-8")).get("agent") != pj.get("agentName"):
                errs.append("settings.json.agent != plugin.agentName")
        except Exception as e:
            errs.append(f"settings.json 非法: {e}")

    agents_dir = pkg / "agents"
    if agents_dir.is_dir():
        for md in sorted(agents_dir.glob("*.md")):
            fm = _fm(md)
            if not fm:
                errs.append(f"{md.name}: frontmatter 缺失")
                continue
            if fm.get("name") != md.stem:
                errs.append(f"{md.name}: frontmatter name != 文件名")
            if "tools" in fm:
                errs.append(f"{md.name}: frontmatter 不得含 tools 字段")
    for forbidden in (".lsp.json",):
        if (pkg / forbidden).exists():
            errs.append(f"禁用文件: {forbidden}")
    for sub in ("agents", "skills"):
        if (pkg / ".codebuddy-plugin" / sub).exists():
            errs.append(f".codebuddy-plugin/{sub}/ 必须位于包根")
    return errs


def official_validator(validator: Path, pkg: Path = PKG) -> tuple:
    """隔离副本调用平台官方校验器，返回 (ok, 原始输出)。不触碰用户安装环境。"""
    validator = Path(validator)
    if not validator.is_file():
        return False, f"官方校验器不存在: {validator}"
    tmp = Path(tempfile.mkdtemp(prefix="opc-platform-"))
    try:
        target = tmp / "plugins" / "marketplaces" / "my-experts" / "plugins" / "opc-market-insight-team"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(pkg, target, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
        env = dict(os.environ, WORKBUDDY_CONFIG_DIR=str(tmp))
        r = subprocess.run([sys.executable, str(validator), str(target)],
                           capture_output=True, text=True, timeout=120, env=env)
        out = (r.stdout + r.stderr).strip()
        return (r.returncode == 0 and "error(s)" not in out), out
    except Exception as e:
        return False, f"官方校验器执行异常: {type(e).__name__}: {e}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def self_test() -> int:
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("[OK]   " if cond else "[FAIL] ") + label)
        ok = ok and cond

    tmp = Path(tempfile.mkdtemp(prefix="opc-plat-self-"))
    try:
        def fresh(tag):
            d = tmp / tag / "opc-market-insight-team"
            shutil.copytree(PKG, d, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
            return d

        good = fresh("green")
        check("绿证 原样包全判据通过", run_checks(good) == [])

        cases = [
            ("tags 数量改为 2", lambda d: _patch(d, "tags", lambda v: v[:2]), "tags 应恰 3 个"),
            ("categoryId 改为非法值", lambda d: _patch(d, "categoryId", lambda v: "99-Invalid"), "categoryId 不在 12 类"),
            ("defaultInitPrompt 篡改", lambda d: _patch(d, "defaultInitPrompt", lambda v: {"en": "x", "zh": "x"}), "defaultInitPrompt"),
            ("profession 与 displayName 不一致", lambda d: _patch(d, "profession", lambda v: {"en": "x", "zh": "x"}), "profession"),
            ("plugin 与 name 不一致", lambda d: _patch(d, "plugin", lambda v: "other"), "plugin != name"),
        ]
        for i, (label, mutate, expect) in enumerate(cases, 1):
            d = fresh(f"red{i}")
            mutate(d)
            errs = run_checks(d)
            check(f"红证 R{i} {label} → 判红", any(expect in e for e in errs))

        # 角色卡 frontmatter 注入 tools 字段
        d = fresh("red6")
        p = d / "agents" / "opc-pain-miner.md"
        p.write_text(p.read_text(encoding="utf-8").replace("---\n", "---\ntools: glob\n", 1), encoding="utf-8")
        check("红证 R6 角色卡含 tools → 判红", any("tools" in e for e in run_checks(d)))

        restored = fresh("restored")
        check("回绿 还原后全判据再次通过", run_checks(restored) == [])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("--- validate_platform 自检: %s ---" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def _patch(pkg: Path, key: str, fn):
    p = pkg / ".codebuddy-plugin" / "plugin.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d[key] = fn(d.get(key))
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="OPC 平台合规机检 2.0.0")
    ap.add_argument("--pkg", default=str(PKG))
    ap.add_argument("--validator", help="平台官方校验器路径（可选），在隔离副本上实跑")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    errs = run_checks(Path(args.pkg))
    print("=== OPC 平台合规机检 ===")
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
    else:
        print(f"[OK]   内嵌规则 {len(CATEGORY_IDS)} 类枚举 / 基础字段 / Team 结构 / 角色卡 / settings 全通过")
    if args.validator:
        ok, out = official_validator(Path(args.validator), Path(args.pkg))
        print("[OK]   平台官方校验器实跑: exit 0 / error 0" if ok else "[FAIL] 平台官方校验器实跑:\n" + out[-1200:])
        if not ok:
            errs.append("official_validator")
    print("--- 结论: %s ---" % ("PASS" if not errs else "FAIL"))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
