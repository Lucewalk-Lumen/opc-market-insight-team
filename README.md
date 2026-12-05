# OPC市场立项团

一个由 6 名角色组成的**执行型**专家团，专为 OPC（One Person Company，一人公司）创业者**端到端跑完**市场需求分析：不止给方向建议，而是把证据真正筛一遍、把交付物真正产出——识别目标用户、深挖痛点、评估竞争格局、发现可立项机会，并交付一份可直接交给 `opc-launch` 的《市场需求与机会分析报告》+「立项建议卡」。

> **EN** — A six-role market-demand insight crew for OPC solo founders: target-user identification, pain-point mining, competitive landscape assessment and opportunity discovery — grounded in the founder's own materials and reusable assets.

**类型**：Team 型（多角色协作团队）
**版本**：2.0.0

## 为什么需要这个团（定位与差异化）

**先说清楚边界（重要）**：OPC 家族里并非只有本团做前端分析。`opc-expert-skill-growth`（OPC 专家技能产品增长团）已内置 `market-intelligence-analyst`（竞品与画像研究员 + 证据分级）与六维机会打分门禁，专门服务「在 WorkBuddy 上造什么技能卖」。本团**不与之重复**，而是补它不做的三块，构成真实差异：

1. **证据底盘内建（核心）**：专属「知识证据官」把你在会话中提供的资料、口述与既有认知（行业积累、竞品印象、一手调研、产品想法等，完整能力域清单见资产集成映射）盘点成带编号的证据底盘——增长团只查公开市场，本团以你的自有资料为底盘。
2. **OPC 一人公司承载可行性（借力而非重造）**：机会评分的可行性块直接沿用 `opc-business-design` 2.2.1 六维利基评分（市场体量 / 竞争友好度 / 盈利潜力 / 资源匹配度 / 增长趋势 / 风险可控度），并衔接 `opc-company-expert` 办企业可行性；任何机会都过「一人公司能否承载」硬闸门。
3. **通用市场，不限于 WorkBuddy**：本团可分析你带来的任意市场/需求，而非只回答「在平台上卖什么技能」。

> 与 `opc-expert-skill-growth` 的关系：当分析对象就是「在 WorkBuddy 上该造/卖什么技能」时，主理人会建议你直接调用它，本团退居自有资料佐证；其余通用市场需求分析由本团承接。两者互补不冲突。详见 `skills/opc-market-toolkit/references/asset-integration-map.md`。

## 它实际执行什么（不是只给建议，而是跑出可交付物）

本团是「执行型」市场分析团队，不是咨询式给方向。一次完整运行，主理人司察会调度成员把下面每一步**真正跑出来**：

1. **盘点并沉淀你的自有证据**：甄籍把你本次会话提供的资料、口述与既有认知逐条盘点，产出带来源标注与 `[E#]` 编号的「证据底盘」，后续每一步都锚定在这份底盘上，不空谈。
2. **画出可触达的真实用户**：喻众用三维收敛切片产出 Persona 卡 + 种子用户清单（拒绝「中小企业主」式伪画像）。
3. **挖出真痛点并标付费阻力**：辛彻用 JTBD、痒/痛/爽分级、伪需求判定，给出「愿不愿意付、被什么挡住」。
4. **摸清竞争格局与可切空白**：顾衡画出四类对手图谱 + 2×2 空白验伪 + OPC 可切缝隙。
5. **跑脚本双块打分与排序**：纪遇调用 `market_score.py` **真实执行**需求4维 × OPC可行性6维，输出综合分、S/A/B/C 分级、可行性闸门与排序，缺块自动标「未评估」不排名。
6. **交付可直接接手的立项建议卡**：司察汇编成《市场需求与机会分析报告》+「立项建议卡」（目标客户 / 核心痛点 / 交付物 / 收入模式 / 主要成本 / 不可替代点 / 最大风险），字段对齐 `opc-launch`，可直接进入 0→1 开办陪跑。

> 差异点（自有资料底盘 + OPC 承载硬筛）让这些执行结果**更可信、更可落地**；但执行本身——把分析真正跑完、把交付物真正产出——是本团的一线价值，不靠差异化替代。

## 一次运行产物地图（阶段 → 角色 → 产出物）

一次完整运行（Workflow A）会真实落下面这些产物，全部以模板为骨架、以脚本/检索为引擎：

| 阶段 | 执行角色 | 产出物（模板 / 脚本） | 落点 / 去向 |
|------|---------|---------------------|------------|
| Phase 1 证据底盘 | 甄籍 | 《证据底盘与资产地图》（`templates/evidence-chassis.md`），带 `[E#]` 编号 | 供 P2–P4 引用，下游按编号引用 |
| Phase 2 目标用户 | 喻众 | 《目标用户画像表》（`templates/user-persona.md`） | 汇入报告 §2 |
| Phase 3 痛点 | 辛彻 | 《痛点分级矩阵》（`templates/pain-matrix.md`） | 汇入报告 §3 |
| Phase 3 竞争 | 顾衡 | 《竞品地图》（`templates/competition-map.md`） | 汇入报告 §4 |
| Phase 4 机会 | 纪遇 | 《机会打分卡》（`templates/opportunity-scorecard.md`）+ `market_score.py` **实跑** | 汇入报告 §5 |
| Phase 5 汇编 | 司察 | 《市场需求与机会分析报告》（`templates/report-template.md`）+ 立项建议卡 | 交付 + WF-4 下游 |

> 每个模板位于 `skills/opc-market-toolkit/templates/`；每段产出都经主理人「证据闸门」逐条核对来源，仅靠推断的结论标「待验证-假设」。

## 团队成员与职责边界

| 角色 | 花名 | 职责边界（只做自己那一维） |
|------|------|--------------------------|
| 主理人 | 司察 | 诊断目标、编排调度、证据闸门、汇编裁决；**不代写任何成员产出** |
| 知识证据官 | 甄籍 | 只做证据底盘：盘点会话资料与用户已有资产、衔接 OPC 方法论，产出可引用证据与资产地图；不做市场判断 |
| 用户研究官 | 喻众 | 只做「谁」：人群细分、画像、需求强度、可触达性、种子清单 |
| 痛点挖掘官 | 辛彻 | 只做「痛不痛、愿不愿付」：痛点真实性、痒/痛/爽分级、付费阻力、伪需求 |
| 竞争分析官 | 顾衡 | 只做「谁在做、空白在哪」：竞品/替代方案地图、空白验伪、竞争强度、OPC 可切缝隙 |
| 机会发现官 | 纪遇 | 只做「哪个值得做」：需求4维+可行性6维双块打分、排序、7 天验证路径 |

> 边界纪律：任何跨维问题由主理人通过 Workflow 编排，成员不越域；所有专业产出由对应成员输出后经主理人中转汇编。

## 统一调用方式

- **整团调用（默认）**：在专家中心召唤「OPC市场立项团」，主理人 `opc-market-insight-team-team-lead` 自动接管，按需调度成员。
- **单成员直调**：也可直接召唤某一成员只答一维，例如只问「我的目标用户是谁」→ 直接 `opc-user-researcher`。
- **主理人内置路由 + 预设 Workflow**：
  - Workflow A 完整市场需求与机会分析（默认）
  - Workflow B 单点深挖
  - Workflow C 竞争格局专项
  - Workflow D 机会打分与立项
- **共享技能 `opc-market-toolkit`**：7 份可填写模板（画像表/痛点矩阵/竞品地图/打分卡/证据底盘/假设与缺口总表/报告）+ `market_score.py` 双块加权打分（需求4维 + OPC可行性6维，含可行性闸门）与敏感度排序 + 14 份方法文献（含契约、阶段 gate、状态机、术语、时效、吸收登记、交付放行、平台合规、下游衔接、验证规程）+ 8 个可复跑自检工具。
- **可调用子流程**：`skills/opc-market-toolkit/references/callable-workflows.md` 把「引用」升级为可执行 SOP —— WF-1 上游让渡 `opc-expert-skill-growth`、WF-2 借力 `opc-business-design` 补齐可行性六维、WF-3 委托行业/竞品深度取证、WF-4 立项建议卡交接下游。每条含触发条件、调用步骤、回传格式、失败降级，并强制「先查后调、不虚构可用」。

## 交付物

《市场需求与机会分析报告》+ **立项建议卡**（字段对齐下游 opc-launch，可直接衔接进入「0→1 开办陪跑」）。

## 边界（重要）

- 不承诺收入、不承诺流量、不编造市场数据或政策条款与文号。
- 结论标注证据来源（用户口述 / 会话资料 / 公开检索 / 推断）；仅靠推断支撑的标「待验证-假设」。
- OPC 可行性是硬筛：可行性六维（尤其资源匹配度 / 市场体量 / 风险可控度）任一过低的机会须降级并标注「一人公司承载存疑」。
- 涉及重大经营决策，建议结合独立判断或咨询专业人士。
- 不主动获取系统权限；不预设、不读取任何本机知识库或笔记路径；仅在用户于会话中主动提供资料或明确指定位置时按需处理，并在报告中如实标注来源。

## 免责声明

本专家团及其所有产出由 AI 基于通用市场研究方法、你提供的资料与公开信息生成，**不构成法律、税务、财务或投资意见**。市场规模、竞争与政策信息具有时效性与区域性，请以最新公开数据与主管部门口径为准。

## 头像

头像由 `ImageGen` 生成在 `avatars/` 目录下（团队 1 张 + 成员 6 张，统一 deep-teal 风格）。如需替换：PNG/JPG，512×512，≤500KB。

## 安装 / 注册 / 打包

专家已落在专家目录：

```
${OPC_INSTALL_DIR}
```

注册（使其出现在专家中心）：

由平台侧工具完成注册，本包不携带注册脚本；
也可在专家中心「导入专家包」选择本包 zip，由平台完成注册。

打包分享：

由平台侧工具完成打包，本包不携带打包脚本；
生成的 zip 路径见交付清单。

生成的 opc-market-insight-team.zip 可直接上架或分发，包内不含本机路径与个人信息。上架到专家市场见 https://open.workbuddy.cn/docs/expert 。

本包已按规范自查：目录结构、plugin.json 必填字段、displayDescription 中文字数 40-50（按 len() 口径）、tags/quickPrompts 各 3 个、defaultInitPrompt 与 quickPrompts[0] 一致、settings.json 的 agent 与 agentName 一致、头像 512×512 且单张 ≤500KB、.zip 顶层目录为 opc-market-insight-team/。

版本变更见 CHANGELOG.md；安装升级、回滚与后续更新提醒见 UPGRADE.md

## 更新与发布

- 每次更新须从源包重新打包，不在旧 zip 上补丁式修改
- 后续更新须换版本号和名字（团名 / 成员名 / 职业头衔 / 包标识四层同步），版本号单调递增
- 发布前先在沙箱里试一遍，未过沙箱测试不进入放行

完整的覆盖升级三步、回滚三步与后续更新提醒，见 UPGRADE.md。

## 首次配置

**无需手工配置即可使用**。包内仅含 2 个平台级占位符，均由平台自动处理：

| 占位符 | 含义 | 配置方式 |
|---|---|---|
| `${OPC_INSTALL_DIR}` | 本包安装目录（仅落位指引） | 由平台导入时自动确定，仅供查看落位，不需要手工配置 |
| `${CODEBUDDY_SKILL_DIR}` | 平台运行时注入 | 用于定位 `market_score.py` 与模板目录，由平台自动注入，**不需要手工配置** |

**数据与路径边界**：本包不预设、不依赖任何本机知识库、技能文件夹或笔记库路径，不含本机绝对路径与个人信息。证据一律来自你在会话中提供的资料、口述与公开检索。希望引用自有资料时，直接把内容粘贴或上传到会话即可；如你明确指定某个位置，甄籍按需读取并在报告中如实标注来源。

## 快速试用（首次运行示例）

1. **直接开跑（无需配置）**：所有证据来自你在会话中提供的资料与公开检索；想让甄籍引用你的自有资料，把相关内容粘贴或上传到会话即可，未提供的相关判断会标「待验证-假设」。
2. **召唤整团**：在专家中心召唤「OPC市场立项团」，或直接说默认开场白（见 `plugin.json` 的 `defaultInitPrompt`）。主理人司察会先诊断你的状态（方向模糊 / 有方向待验证 / 已有业务待突围），再决定走 Workflow A–D。
3. **看交付物**：最终拿到《市场需求与机会分析报告》+「立项建议卡」。报告第 10 节附免责声明；任何仅靠推断的结论都标「待验证-假设」，不会写成确定判断。
4. **单点直调**：只想问一维时，直接召唤对应成员（如 `opc-competition-analyst` 问竞品空白），跳过完整编排。
5. **自己跑打分器**（可选）：
   ```bash
   python3 "${CODEBUDDY_SKILL_DIR}/scripts/market_score.py" \
     --opp "机会A,4,5,4,5" --feas "机会A,4,5,4,5,3,4"
   ```
   缺任一整块会标「未评估」不参加排名；可用 `--json-out result.json` 把结果交给下游 `opc-launch`。

## 完整链路与治理（2.0.0）

本团把「可复核的完整链路」作为内建能力：

| 层 | 载体 | 作用 |
|---|---|---|
| 契约真源 | `skills/opc-market-toolkit/contract.json` | 维度、权重、分级、闸门、阶段、模板字段、状态字段、术语、规则编号只在此登记 |
| 阶段 gate | `skills/opc-market-toolkit/references/opc-flow-phase.md` | Phase 0–5 的输入 / 输出 / 出口 gate；产物先落盘再进下一阶段 |
| 输出契约 | `skills/opc-market-toolkit/references/opc-contract.md` | 固定章节、消费输入四列、回传握手五项、一落点一写手 |
| 状态机 | `skills/opc-market-toolkit/scripts/run_state.py` + `STATUS.md` | 8 字段断点续跑，`next_stage == last_completed_stage + 1`，跳阶段判红 |
| 下游衔接 | `skills/opc-market-toolkit/references/opc-downstream-handoff.md` + `skills/opc-market-toolkit/scripts/downstream_handoff.py` | 立项建议卡 7+2 字段契约、机器可读交接物、六维口径差异登记（契约级，非真机） |
| 平台合规 | `skills/opc-market-toolkit/references/opc-platform-compliance.md` + `skills/opc-market-toolkit/scripts/validate_platform.py` | 平台字段规范快照、官方校验器隔离实跑、无 JSON Schema 的如实披露 |
| 验证规程 | `skills/opc-market-toolkit/references/opc-verification-protocol.md` + `skills/opc-market-toolkit/scripts/evidence_probe.py` / `skills/opc-market-toolkit/scripts/threshold_sensitivity.py` | 证据反查、阈值校准（合成数据显式标注）、三档标注 |
| 自检 | `validate_contract.py` / `market_score.py --self-test` / `dual_proof.py` / 4 个扩展工具 `--self-test` / `examples/run_e2e.py` | 契约对账、绿红双证、离线端到端（14 项产物） |
| 交付 | `skills/opc-market-toolkit/references/opc-delivery.md` | Go/No-Go 一票否决、脱敏、干净打包、回滚、未验证项披露 |

**一次运行的产物地图（可落盘复核）**：`opc-runs/<run-id>/` 下 `STATUS.md`、`p0-task-brief.md`、`p1-evidence-chassis.md`、`p2-user-persona.md`、`p3-pain-matrix.md`、`p3-competition-map.md`、`p4-opportunity-scorecard.md`、`p4-score-output.txt`、`p4-score-result.json`、`p5-handoff.json`、`市场需求与机会分析报告.md`、`假设与缺口总表.md`。报告为 10 节固定结构，第 8 节假设与缺口总表、第 10 节免责声明必附。

**复跑全部自检**：

```bash
cd skills/opc-market-toolkit
python3 scripts/validate_contract.py
python3 scripts/market_score.py --self-test
python3 scripts/run_state.py --self-test
python3 scripts/dual_proof.py
python3 scripts/validate_platform.py --self-test
python3 scripts/downstream_handoff.py --self-test
python3 scripts/evidence_probe.py --self-test
python3 scripts/threshold_sensitivity.py --self-test
python3 examples/run_e2e.py
```

## 包体边界

本包自含全部自有资产与可复跑方法，**不外挂、不引用任何包外资料路径**；第三方素材本体不随包分发，包内不复制第三方内容。方法能力的回归清单见 `skills/opc-market-toolkit/references/opc-asset-register.md`。

## 未验证项与需补齐材料

以下四类**尚未跑通**，本包不以静态检查或演示样例冒充已验证：

| 类型 | 用途 | 不补的后果 |
|---|---|---|
| 下游包 `opc-launch` / `opc-business-design` 的可用环境或接口样例 | 验证立项建议卡真能被接手 | 下游衔接只能停留在字段约定 |
| 运行时取证质量（公开检索与资料获取的相关性、查全查准） | 验证运行时能真实获取可用证据 | 证据结构校验已实测（见「验证边界」），取证质量仍待运行时评估 |
| 多机会并排的真实打分数据集（≥3 个机会 × 10 维，带来源） | 验证分级阈值与闸门在真实分布下不失真 | 只能使用演示数据 |
| 六角色真实多智能体运行时联调记录（含退回 / 降级 / 注入用例） | 验证编排与证据闸门在真实运行时成立 | 全部验证停留在静态与脚本层 |

详见 `skills/opc-market-toolkit/references/opc-delivery.md`。

## 验证边界（如实披露）

本团对每项能力如实标注验证层级，不以演示或推断冒充实测：

- **下游衔接**：立项建议卡 7+2 字段契约、机器可读交接物 `p5-handoff.json`、字段溯源映射与六维口径差异登记为**契约级**成果；下游包安装态联调尚未执行，非真机联调。
- **证据结构校验**：`[E#]` 证据编号连续性与来源标注完整性可由 `evidence_probe.py` 自动复核（结构级，不读取任何本机目录）；运行时取证质量待真实使用评估。
- **阈值校准**：阈值敏感性读数基于显式标注的**合成数据**，不证明业务合理性；提供空白 `real-data-template.csv` 供填入真实数据。
- **平台合规**：按平台内置字段规范机检，并经官方校验器隔离实跑通过；平台未提供 JSON Schema 文件，未做 schema 级验证。
- **真实多智能体运行时联调**：尚未执行，需真实多智能体运行环境；详见上文「未验证项与需补齐材料」。

规程详见 `skills/opc-market-toolkit/references/opc-verification-protocol.md`。
