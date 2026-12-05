# 运行状态机与断点续跑

> 机器可读版本：`../contract.json` 的 `status`；实现：`../scripts/run_state.py`。
> 目的：让 Phase 0–5 的状态**落在文件上**，不依赖会话记忆；崩溃、换会话、退回均可从断点继续。

## 一、工作目录契约

每次业务运行建立 `opc-runs/<run-id>/`，`run-id` 格式 `<yyyymmdd>-<HHMMSS>-<英文短词>`，一经建立不得更改。目录内：

```
STATUS.md                      状态文件（唯一写手：run_state.py）
p0-task-brief.md               P0 产物
p1-evidence-chassis.md         P1 产物
p2-user-persona.md             P2 产物
p3-pain-matrix.md              P3 产物（痛点）
p3-competition-map.md          P3 产物（竞争）
p4-opportunity-scorecard.md    P4 产物
p4-score-output.txt            打分器文本输出
p4-score-result.json           打分器机器可读输出
市场需求与机会分析报告.md        P5 产物
假设与缺口总表.md              P5 产物
```

## 二、STATUS 八字段（缺一即判红）

| 字段 | 含义 | 取值 |
|---|---|---|
| `run_id` | 运行标识 | 上述格式 |
| `stage` | 当前阶段目录 | P0…P5 |
| `status` | 阶段状态 | completed / returned / truncated / interrupted / pending |
| `last_completed_stage` | 最深已完成阶段序号 | 0–5 |
| `next_stage` | 下一阶段序号 | 1–6 |
| `mode` | 运行模式 | active / degraded |
| `resume_from` | 断点阶段 | P0…P5 或 none |
| `artifacts_manifest` | 已落盘产物清单 | 相对路径列表 |

**不变量（R-006）**：`next_stage == last_completed_stage + 1`，否则判红。字段解析失败一律输出 `not_collected`，不崩溃、不猜值。

## 三、状态迁移表

| 当前 | 事件 | 下一状态 | 写回 |
|---|---|---|---|
| pending | 阶段开始 | in-progress（记为 pending + 备注） | 不改 last_completed_stage |
| pending / returned | 出口 gate 通过 | completed | last_completed_stage += 1；next_stage += 1；产物追加 manifest |
| pending / returned | 出口 gate 未过 | returned | 阶段号不变；记录未过原因 |
| 任意 | 输出截断 | truncated | 保留已落盘产物，resume_from = 当前阶段 |
| 任意 | 用户中止 | interrupted | 保留全部产物与 STATUS，禁止删除 |
| interrupted / truncated | 恢复 | pending | 从 `resume_from` 重做当前阶段 |

约束：① 退回计数按「项」不按「轮」，同一项最多 2 轮；② `degraded` 模式须在报告中标注降级影响；③ 状态只追加不删行，回滚同样记一条迁移。

## 四、回切规则

1. 只读 `STATUS.md` 判定进度，**不凭对话记忆断言**。
2. 取 `last_completed_stage` 为完成点，其下一阶段重做。
3. 校验 `artifacts_manifest` 中每个文件存在且非空；缺失则该阶段视为未完成。
4. 校验所有已完成阶段的产物先于下游阶段存在（时间戳或显式登记）。
5. 校验通过后由主理人按 `opc-flow-phase.md` 的编排串继续。

## 五、可观察性

- 机器可扫行：`metrics: 阶段 | 状态 | 成员轮数 | 起止时间`。
- 每阶段通报采用三列表（见 `opc-flow-phase.md` §四），门控列必须附依据。
- 报告中的完成度须带分子分母（已验证阶段数 / 总阶段数），只计入有验证证据的阶段。
- 失败、跳过、与预期不符放收尾报告第一句。

## 六、命令

```bash
python3 "${CODEBUDDY_SKILL_DIR}/scripts/run_state.py" init --run-id <id> --root <run-dir>
python3 "${CODEBUDDY_SKILL_DIR}/scripts/run_state.py" complete --root <run-dir> --stage P1 --artifact p1-evidence-chassis.md
python3 "${CODEBUDDY_SKILL_DIR}/scripts/run_state.py" status --root <run-dir>
python3 "${CODEBUDDY_SKILL_DIR}/scripts/run_state.py" resume --root <run-dir>
python3 "${CODEBUDDY_SKILL_DIR}/scripts/run_state.py" --self-test
```
