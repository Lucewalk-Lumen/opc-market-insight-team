# 吸收登记表与落地对照表

> 纪律：**没有检查项的借鉴，是许愿不是吸收**。任何「从别的材料借鉴了什么」都必须落到载体 + 检查项 + 复核命令，否则不予登记为已吸收。
> 本表只增不删：撤销吸收时改状态、写理由，不删行——删行即断历史。

## 一、登记表五列

| 来源（包/文档/路径） | 条目（吸收什么） | 为什么吸收 | 落点文件:章节 | 状态 |
|---|---|---|---|---|
| （事例材料或方法文献） | （设计/字段/流程/交互） | （解决本团哪个缺口） | （文件:章节） | 已吸收 / 部分吸收 / 仅登记不吸收 |

状态三态：
- **已吸收**：已落判据或实现，且有复核命令。
- **部分吸收**：仅摘录未落判据，须写明待补检查项。
- **仅登记不吸收**：评审后显式丢弃，必须写丢弃理由。

## 二、落地对照表四列（借鉴项 → 载体 → 检查项 → 复核命令）

| 借鉴项 | 载体 | 检查项 | 复核命令 |
|---|---|---|---|
| 阶段目录与出口 gate | `opc-flow-phase.md`、`contract.json.phases` | R-005：6 个阶段各有 input/output/exit_gate | `python3 .../scripts/validate_contract.py` |
| 统一输出契约与回传握手五项 | `opc-contract.md` | R-004：模板必含登记字段 | 同上 |
| 契约单一真源 | `contract.json` | R-002：维度/权重/阈值与实现一致 | 同上 |
| 状态机与断点续跑 | `opc-run-status.md`、`run_state.py` | R-006：8 字段齐全、不变量成立 | `python3 .../scripts/run_state.py --self-test` |
| 绿红双证 / 变异自证 | `skills/opc-market-toolkit/scripts/dual_proof.py` | R-003 / R-009：注入缺陷必判红、还原回绿 | `python3 skills/opc-market-toolkit/scripts/dual_proof.py` |
| 术语只增不删 | `opc-terminology.md` | 术语表含「已废弃别名」列且不删行 | `python3 .../scripts/validate_contract.py` |
| 知识新鲜度 L1/L2/L3 | `opc-knowledge-freshness.md` | 报告免责声明与时效标注行存在 | 同上 |
| Go/No-Go 一票否决 | `opc-delivery.md`（验收清单为包外沙箱门禁产物，不随包分发） | A1–A8 全 PASS 才放行 | 包外沙箱门禁（不随包分发）：`python3 04-门禁/test_candidate.py` |
| 逐文件指纹去重口径 | 包外历史资产索引（不随包） | R-008：包内无第三方素材本体 | 同上 |
| 独立质检只判不改、最多 2 轮 | `opc-flow-phase.md` §五 | P5 出口 gate 含该条 | `python3 .../scripts/validate_contract.py` |
| 追加式机检（既有判据一字不放宽） | 包外沙箱门禁 `test_candidate.py`（不随包分发） | check1–7 保留 + check8–16 追加 | 包外沙箱门禁（不随包分发）：`python3 04-门禁/test_candidate.py` |
| 演示样例与真实结论分离 | `examples/README.md` | 样例文件含「虚构演示数据」标注 | `python3 .../examples/run_e2e.py` |

## 三、死链豁免登记

2.0.0 生产化断链清理后，包内**不再引用任何包外文件路径**（兄弟包借力改为概念层口径与运行时路由，平台规范引用改为描述性来源），`contract.json.deadlink_exempt` 已清空为 `[]`。任何新增外链须先在契约登记豁免并回填本表，否则门禁判红。

> 变异自证：注入一条虚构模板引用，门禁必须判红；还原后必须回绿（由 dual_proof.py 的 R7 场景覆盖）。

## 四、硬纪律

1. **先登记，后落地**：未登记行的实现不得进入交付包。
2. **落点必须可执行**：判据类 → `contract.json` + 门禁函数；纪律类 → 角色卡 + 出口 gate；格式类 → `references/` 独立文献 + 被引用。
3. **包体边界**：第三方素材本体不随包分发、不由包内读取；本包只保留自含方法要点与包内实现，不外挂任何包外资料路径。
4. **扩展续号**：新增规则在 `contract.json.rules_registry` 续号，编号一旦被引用不得改义；未用号不宣称。
