# 平台合规快照与实测规程（2.0.0）

> 本文件把「平台结构合规」从**静态推断**升级为**实测**。依据为平台内置专家开发规范与官方校验器；不引用第三方抓取快照。

## 1. 权威依据层级

| 层 | 载体 | 性质 | 用途 |
|---|---|---|---|
| L1 | 平台内置 `expert-manager` 的官方字段规范 | 官方字段规范 | 必填/可选字段、类型约束 |
| L2 | 同包 `SKILL.md` | 官方开发规范主文档 | 铁律、`categoryId` 12 类枚举 |
| L3 | 平台官方可执行校验器 | **官方可执行校验器** | 平台实际认什么，唯一可执行真源 |
| L4 | 第三方专家团抓取的标准快照 | 参考 | 仅作交叉核对，不单独作准 |

**如实披露**：平台**未提供** `plugin.json` 的 JSON Schema 文件（抽样核验平台已收录专家包均未内嵌 `$schema`，带 `$schema` 声明的均为 connector 包且指向远程 URL）。因此本包采用「字段规范快照 + 官方校验器实跑」替代 schema 校验，不宣称已做 schema 级验证。

**标准漂移登记**：第三方快照列 `categoryId` 15 类，平台内置规范为 **12 类**；必填字段口径也不一致。本包一律以 L1–L3 为准，`categoryId` 取 `12-IndustryConsultant`。

## 2. 关键判据（从 L1–L3 提炼，机检落点 `validate_platform.py`）

| 判据 | 规则 | 校验器等级 |
|---|---|---|
| 基础字段 | `name` / `version` / `description` 必填；`name` 为 kebab-case | error |
| 类型 | `expertType` ∈ {agent, team}；`agentName` 有业务语义、不得为泛化 `team-lead` | error |
| 一致性 | `plugin == name`；`defaultInitPrompt` 与 `quickPrompts[0]` 一致（校验器为 warning，本包按 error 收紧） | error / 收紧 |
| 展示 | `displayName` / `profession` / `displayDescription` / `defaultInitPrompt` 均为 `{en, zh}` 且非空 | error |
| Team | `profession == displayName`；`teamInfo.memberAgents` 不含主理人；`members[]` 含 role=lead | error |
| 数量 | `tags` 恰 3 个、`quickPrompts` 恰 3 个 | error |
| 分类 | `categoryId` ∈ 12 类枚举 | error |
| 资源 | `agents[]` 路径存在；`skills[]` 目录含 `SKILL.md` | error |
| 角色文件 | frontmatter `name` == 文件名；**不得含 `tools` 字段** | error |
| 配置 | `settings.json` 的 `agent == plugin.agentName` | error |
| 结构 | `.codebuddy-plugin/` 不在其子目录放 agents/skills；无禁用目录与 `.lsp.json` | error |

## 3. 隔离实跑（不触碰用户安装环境）

官方校验器会检查目标目录是否位于默认专家目录；源码不在该目录时会产生**位置性 error**，与包内容无关。本包采用隔离副本方式：

```bash
# 由 validate_platform.py --validator <官方校验器路径> 自动完成：
# 1) 建临时配置根 T
# 2) 复制源码到 T/plugins/marketplaces/my-experts/plugins/opc-market-insight-team
# 3) WORKBUDDY_CONFIG_DIR=T 调用官方校验器
# 4) 读回退出码与原始输出，清理临时目录
```

**实测读数（本快照核实时刻）**：官方校验器输出 `✅ Expert package is valid!`，退出码 0，error 0 / warning 0。位置性 error 通过隔离副本消除，未放宽任何内容判据。

## 4. 本包额外收紧项

平台校验器把 `defaultInitPrompt` 首条一致判为 warning，本包按 **error** 处理；平台不检查 `skills/` 内文档一致性，本包由 `validate_contract.py` 补齐。收紧项一律单独登记，不与平台判据混写。

## 5. 快照指纹与时效

- 规范文件、主文档、校验器三份的 SHA-256 与抓取日期登记于开发期审计档案（不随包分发，包内不写本机绝对路径）。
- 平台版本升级后须重取指纹并重跑隔离校验；连续两轮指纹一致才可沿用本快照。
- 结论旁附时效标注行（见 `opc-knowledge-freshness.md`）；本快照标注为「已核实于本快照，来源：平台内置包」。
