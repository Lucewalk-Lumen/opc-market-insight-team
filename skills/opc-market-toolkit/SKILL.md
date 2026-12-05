---
name: opc-market-toolkit
display_name: OPC市场立项工具箱
display_name_en: OPC Market Launch Toolkit
description: OPC市场立项工具箱。提供目标用户画像表、痛点分级矩阵、竞品地图、机会打分卡、证据底盘与资产地图、市场需求分析报告模板，以及 market_score.py 用于双块打分（需求4维 + OPC可行性6维，含可行性闸门）与敏感度排序；另含可调用子流程 SOP（上游让渡与下游衔接）。当需要为 OPC 一人公司输出结构化市场需求分析、填充模板或做机会打分时使用。
description_zh: OPC市场立项工具箱。提供目标用户画像表、痛点分级矩阵、竞品地图、机会打分卡、证据底盘与资产地图、市场需求分析报告模板，以及 market_score.py 用于双块打分（需求4维 + OPC可行性6维，含可行性闸门）与敏感度排序；另含可调用子流程 SOP（上游让渡与下游衔接）。当需要为 OPC 一人公司输出结构化市场需求分析、填充模板或做机会打分时使用。
description_en: Shared toolkit for the OPC Market Demand Insight Crew. Provides target-user persona, pain-level matrix, competitive map, opportunity scorecard, evidence-chassis and report templates, plus market_score.py for dual-block scoring (4 demand dims + 6 OPC feasibility dims with a feasibility gate) and sensitivity ranking; also includes callable subflow SOPs (upstream handoff and downstream handoff). Use when producing structured market-demand analysis, filling templates, or scoring opportunities for a one-person company.
version: 2.0.0
author: opc-market-insight-team
---

# OPC市场立项工具箱

本技能是「OPC市场立项团」的公共工具箱：**模板负责让输出格式统一且可填写，脚本负责让机会判断可复算，子流程 SOP 负责让「引用」真正变成「可执行调用」**。

## 调用前置

- 本技能不承担对话职责，只在需要产出结构化交付物、做机会打分或决定是否调用外部资产时由团队成员调用。本工具箱是**执行载体**：成员每次交付都落具体文件或真实分数（甄籍底盘点、纪遇实跑 `market_score.py`、各成员填对应模板），而非泛泛建议——它让本团的「执行型」定位有据可依。
- 模板是空白骨架 + 填写说明，直接复制结构填入真实信息后输出，不要把模板原文当答案交给用户。
- 脚本路径通过 `${CODEBUDDY_SKILL_DIR}` 定位，**必须同时给出需求块与可行性块**：
  ```bash
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/market_score.py" \
    --opp "机会A,4,5,4,5" --feas "机会A,4,5,4,5,3,4" \
    --opp "机会B,3,4,3,4" --feas "机会B,3,4,3,4,2,3"
  ```

## 模板清单

| 模板 | 路径 | 什么时候用 |
|------|------|-----------|
| 目标用户画像表 | `templates/user-persona.md` | 用户识别结论落表 |
| 痛点分级矩阵 | `templates/pain-matrix.md` | 痛点真/伪分级与付费意愿 |
| 竞品地图 | `templates/competition-map.md` | 竞品/替代方案制图与空白 |
| 机会打分卡 | `templates/opportunity-scorecard.md` | 双块打分、闸门与排序 |
| 证据底盘与资产地图 | `templates/evidence-chassis.md` | 甄籍证据底盘与资产映射落表 |
| 市场需求分析报告 | `templates/report-template.md` | 主理人最终汇编骨架（10 节，第 8/10 节必附） |
| 假设与缺口总表 | `templates/assumption-gap-register.md` | P5 集中呈现全部待验证项与证据缺口（必附于报告第 8 节） |

## 机会打分脚本

`scripts/market_score.py`（Python 3.9+，零依赖，2.0.0）

**A 需求吸引力（4 维，各 1-5）**
`market` 市场空间、`pain` 痛点强度、`gap` 竞争空隙、`willingness` 付费意愿。
默认权重 market .25 / pain .30 / gap .25 / willingness .20；
可用 `--w-market` / `--w-pain` / `--w-gap` / `--w-willingness` 覆盖（自动归一化）。

**B OPC 承载可行性（6 维，各 1-5）**
`marketSize` 市场体量、`competitionFriend` 竞争友好度（越大=竞争越弱）、
`profit` 盈利潜力、`resourceMatch` 资源匹配度、`growth` 增长趋势、
`risk` 风险可控度（越大=风险越低）。
**口径与权重锁定自 `opc-business-design` 2.2 的六维利基评分，不提供覆盖参数**，以免破坏对齐。

综合 = 0.45×需求 + 0.55×可行性（重定位后偏 OPC 承载）；分级 S≥4.0 / A≥3.3 / B≥2.6 / 其余 C。
输出：两块分项、综合分、分级、可行性闸门、排名、单维 -1 敏感度。
批量用 `--json opportunities.json`（每项含 name + 10 个维度键），落盘用 `--out result.txt`。

**使用纪律（关键）**
1. 十个维度必须来自上游成员（user-researcher / pain-miner / competition-analyst）、
   用户的真实判断，或经 `opc-knowledge-curator` 核实的既有资产产出；不得静默编造。
2. **缺任一整块即标「未评估」，不参与分级与排名**。一个没做 OPC 承载评估的机会
   不得被判 S/A；脚本会单列「未评估机会」并提示补齐。这是消除假绿的硬约束。
3. 可行性闸门：资源匹配度 / 市场体量 / 风险可控度任一 <2 即触发，S/A 封顶 B；
   若原本等级已低于 B，脚本如实写「闸门触发(等级未变)」，不虚报降级。
4. 值非法（0、越界、非数值、块内维度不全）一律报错退出，不静默忽略。
5. 任何仅靠推断支撑的维度，标注「待验证-假设」。

## 可调用子流程（引用 → 执行）

`references/callable-workflows.md` 把资产地图里的「让渡/借力」升级为可执行 SOP：
- **WF-1 上游让渡**：判定「在 WorkBuddy 上造/卖什么技能」→ 路由 `opc-expert-skill-growth`
- **WF-2 可行性复算**：按包内六维标尺（口径沿用 `opc-business-design`）补齐可行性块
- **WF-3 行业/竞品深度取证**：委托用户已确认可用的行业 / 竞品深度研究能力，或按公开检索取证
- **WF-4 下游衔接**：立项建议卡 → `opc-launch` / `opc-practice` / `opc-content-flywheel-team`

每条含触发条件、调用步骤、回传格式、失败降级。主理人在 Phase 0 与 Phase 4 按此判定。

## 参考资料

| 文件 | 内容 |
|------|------|
| `references/opc-methodology-index.md` | OPC 家族方法论索引（定位公式、经营、内容飞轮、证据机制）与衔接点 |
| `references/asset-integration-map.md` | 可复用技能/智能体全量映射（让渡 / 可行性引擎 / 行业竞品 / 调研 / 蒸馏）及调用边界 |
| `references/opc-feasibility-rubric.md` | OPC 可行性六维 1-5 评分锚点（含一人公司资源匹配细化锚点） |
| `references/callable-workflows.md` | 可调用子流程 SOP（上游让渡 / 可行性复算 / 深度取证 / 下游衔接） |
| `contract.json` | **机器可读单一真源**：维度/权重/阈值/闸门/阶段/模板字段/状态字段/术语/规则编号 |
| `references/opc-contract.md` | 统一输出契约：固定章节、消费输入四列、回传握手五项、直调纪律、待补输入索取单 |
| `references/opc-flow-phase.md` | Phase 0–5 输入/输出/出口 gate 与交互纪律三列表 |
| `references/opc-run-status.md` | STATUS 八字段、状态迁移表、产物落盘清单、回切规则 |
| `references/opc-terminology.md` | 术语单一真源（只增不删）与计数口径 |
| `references/opc-knowledge-freshness.md` | 知识新鲜度 L1/L2/L3 与时效标注行 |
| `references/opc-asset-register.md` | 吸收登记五列与落地对照表四列（借鉴项 → 载体 → 检查项 → 复核命令） |
| `references/opc-delivery.md` | Go/No-Go 一票否决、脱敏、干净打包、回滚与未验证项披露 |
| `references/opc-platform-compliance.md` | 平台字段规范快照、官方校验器隔离实跑、无 JSON Schema 的如实披露 |
| `references/opc-downstream-handoff.md` | 立项建议卡 7+2 字段契约、机器可读交接物、六维口径差异登记（契约级，非真机） |
| `references/opc-verification-protocol.md` | 证据反查、阈值校准、材料状态与三档标注规程 |

## 契约、状态机与自检（2.0.0）

- **判据先行**：新增字段/维度/阶段/模板先在 `contract.json` 登记并续号 `rules_registry`，再改实现；「没有检查项的借鉴，是许愿不是吸收」。
- **单一真源**：打分器启动时读取 `contract.json` 并与内置兜底对账，不一致即拒绝运行；报告中的计数一律引用脚本读数。
- **状态落盘**：`scripts/run_state.py` 维护 `STATUS.md`（8 字段 + `next_stage == last_completed_stage + 1`），支持断点续跑；回切只读文件，不依赖会话记忆。
- **可复跑自检**（均可在本包内独立运行）：
  ```bash
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/validate_contract.py"     # 契约 ↔ 实现
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/market_score.py" --self-test
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/run_state.py" --self-test
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/dual_proof.py"             # 绿红双证
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/validate_platform.py" --self-test
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/downstream_handoff.py" --self-test
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/evidence_probe.py" --self-test
  python3 "${CODEBUDDY_SKILL_DIR}/scripts/threshold_sensitivity.py" --self-test
  python3 "${CODEBUDDY_SKILL_DIR}/examples/run_e2e.py"               # 离线端到端（14 项产物）
  ```
- **契约级边界（2.0.0）**：下游衔接为字段契约级（下游包安装态联调尚未执行）；证据校验为证据表结构级（编号连续、来源标注齐全，不读取任何本机目录）；阈值分析使用显式标注的合成数据。三者均**不得**冒充真机联调或真实市场结论，详见 `references/opc-verification-protocol.md`。
- **样例边界**：`examples/` 全为虚构演示数据，仅用于链路验证，不构成市场结论；真实运行时联调仍需用户环境。

## 输出纪律

- 交付物一律**先结论后论证**，每份模板最后必须有一节「我的结论」。
- 证据分层：结论标注来源（用户口述 / 会话资料 / 公开检索 / 合理推断）；仅推断支撑的标「待验证-假设」。
- 证据引用统一用 `[E#]` 编号（由甄籍底盘产出），下游成员引用证据时只写编号、不重抄全文；主理人证据闸门按编号复核。
- 不承诺收入、不承诺流量、不编造市场数据或政策条款与文号。
- 涉及重大经营决策，明确建议结合独立判断或咨询专业人士。
- 禁止在输出中硬编码任何真实 Token、密钥或用户隐私信息。

## 注意事项

- 模板之间可以组合使用，但一次交付不超过 3 份模板，避免信息过载。
- 本工具箱所有口径须与 plugin.json / 各 agent MD 保持一致；改动须同步。
