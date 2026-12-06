<div align="center">

# Euporia（Εὐπορία）

**面向多客户端 AI Agent 的可验证供应链、对比防撞车路由与审批回执执行底座及精选技能集**

[**English**](README.md) · [**简体中文**](README.zh-CN.md) · [**交互式演示工作台**](https://appleweiping.github.io/Euporia/) · [**技能索引**](SKILL-INDEX.md) · [**外部锁定目录**](THIRD_PARTY_SKILLS.md) · [**锁文件**](skills.lock.json)

</div>

---

**Euporia** 取名自古希腊神话中的时序女神 **Εὐπορία**（宙斯与忒弥斯之女，词源 *eu-poria* 意为“充裕供给与顺畅通路”，与代表“路径死锁、能力匮乏与无所适从”的 *Aporia* 形成精准对偶）。它将原本零散堆放在本地与外部仓库中的 `SKILL.md` 技能目录，重构为一套适用于 **Claude Code**、**Codex**、**Cursor**、**OpenCode** 与 **Gemini CLI** 的**可验证供应链、对比边际路由与带审批回执的能力治理运行时**。

开放的 `SKILL.md` 规范虽然让跨 Agent 复用任务经验变得轻便，但在真实工程与桌面日常中，未经治理的技能目录很快会撞上三重瓶颈：裸 `git clone` 引入未校验脚本与许可证污染、平面词频匹配导致相邻技能误触发并撑爆上下文窗口、具有副作用的操作缺乏演练暂存与可回滚回执。**Euporia** 用纯 **Python 3.10+ 标准库**（零外部运行时依赖）补齐了这层缺失的治理中端，同时内置 6 大领域共 9 个打磨完整的自研实战技能，以及 30 个精确锁定 40 位提交哈希的外部上游技能包。

<div align="center">
  <img src="assets/euporia-framework.png" alt="Euporia 能力治理架构图" width="100%" />
</div>

---

## 目录

- [交互式工作台与终端导览](#交互式工作台与终端导览)
- [无治理技能生态的三大核心症结](#无治理技能生态的三大核心症结)
- [核心架构：三阶段能力治理运行时](#核心架构三阶段能力治理运行时)
- [与主流 Agent 技能框架的横向对比](#与主流-agent-技能框架的横向对比)
- [确定性评测与上下文压缩实测指标](#确定性评测与上下文压缩实测指标)
- [六大领域 9 个精选自研技能](#六大领域-9-个精选自研技能)
- [30 个固定提交哈希的外部上游技能包](#30-个固定提交哈希的外部上游技能包)
- [60 秒快速上手](#60-秒快速上手)
- [跨客户端软链接挂载与原生 Stdio MCP 接入](#跨客户端软链接挂载与原生-stdio-mcp-接入)
- [仓库目录结构](#仓库目录结构)
- [质量门禁与持续集成](#质量门禁与持续集成)
- [开源许可](#开源许可)

---

## 交互式工作台与终端导览

为了直观展示系统在真实日常任务中的分流逻辑与安全边界，仓库同时内置了白底纸感编辑部风格的静态网页工作台（[`site/index.html`](site/index.html)，支持中英双语切换）与终端一键导览：

```bash
# 1. 运行终端分步导览（供应链核验 -> 中英文意图分流与拒识 -> 沙盒审批回执生命周期）
PYTHONPATH=src python3 -m euporia demo

# 2. 启动本地交互式网页工作台（浏览器访问 http://127.0.0.1:8765/）
PYTHONPATH=src python3 -m euporia studio --port 8765
```

在网页工作台中可直接体验三项核心交互：
- **四个真实日常任务推演**：涵盖“安全整理积压下载盘并保留旧路径可用”“汇总飞书与微信未读只存草稿绝不乱发”“修改陌生大项目前探明反向爆炸半径”与“挂载第三方技能前核查越权脚本与触发撞车”。你可以在页面上亲手点击 `人工审阅并批准`、`按回执执行`、`按清单撤回`，或点击 `模拟中途篡改参数` 观察 SHA-256 计划封签如何即时冻结越权变更。
- **实时意图试路由沙盒**：输入任意中英文自然语言（或点选易混句、超纲干扰句），实时查看五字段 BM25F 净得分、负向边界抑制项、首位边际区分度，以及按需加载省下的上下文比例。
- **技能书架与一键挂载生成器**：按能力域筛选 9 个本地技能与 30 个上游锁定包，选择目标客户端与操作系统，直接复制非破坏性的软链接或 Windows 目录联接（Junction）命令。

---

## 无治理技能生态的三大核心症结

1. **供应链失锁与脚本越权风险**：
   一个技能包不仅是静态文档，它包含被主模型高度信任的提示词以及继承了本机终端、登录态 Cookie 与网络权限的脚本。直接裸拉上游分支不仅会遭遇远端悄悄变更，还可能引入无约束的 `allowed-tools: Bash(*)` 通配授权、`curl | sh` 远程管道执行、硬编码个人磁盘路径泄露，以及将 GPL / AGPL 或闭源受限内容混入 Apache-2.0 仓库的合规风险。
2. **触发词撞车与上下文窗口膨胀**：
   传统的子串或无权重词袋匹配只要碰上 `book`、`design`、`test`、`微信` 等高频多义词就会盲目触发，既容易把“总结微信未读聊天”误路由到“微信视频号发视频”，也容易在普通工程提问里误激活强个人色彩的顾问人设；若一次性把全部 `SKILL.md` 与参考文档塞进提示词窗口，更会白白吞掉三万余 tokens 的推理空间。
3. **副作用操作缺乏演练与回执**：
   批量移动本地磁盘文件、跨平台回复消息、发布视频或重构陌生代码库时，若缺少“先演练生成哈希回执 -> 人工核对签字 -> 执行并保留回滚清单”的统一契约，一旦模型理解偏差就会造成难以逆转的现场破坏。

---

## 核心架构：三阶段能力治理运行时

### 第一阶段：溯源锁文件与静态信任门禁（`PTG` — `parser.py`, `lockfile.py`, `security.py`）

- **规范化 `SkillIR` 与指针隔离**：解析 `SKILL.md` 的 YAML 元数据（支持多行块标量、内联/缩进列表、`triggers`、`negative_triggers`、`execution_mode`、`license`、`compatibility`），核验 `agents/openai.yaml` 接口契约，并在解析跨平台相对指针时严禁任何符号链接或 `..` 路径逃逸仓库根目录。
- **确定性 Merkle 目录树指纹**：对每个本地技能目录的文件相对路径、可执行位与内容哈希计算确定性树摘要并写入 [`skills.lock.json`](skills.lock.json)（自动剔除 `.local/`、`node_modules/` 等运行期临时目录）：
  $$H_{\text{tree}}(s) = \operatorname{SHA256}\!\Big(\bigoplus_{f \in \mathcal{F}(s)} \big(\operatorname{posix}(f) \;\|\; \operatorname{mode}(f) \;\|\; \operatorname{SHA256}(\operatorname{bytes}(f))\big)\Big)$$
- **静态安全、密钥与路径扫描器**：`euporia audit` 对说明文档、随附脚本及仓库跟踪文件执行跨平台静态检查，拦截提示词越狱指令、`Bash(*)` 无边界通配、远程 Shell 管道执行、本地私钥/凭据读取、`sk-*` / `ghp_*` / `AKIA*` 密钥泄露以及硬编码本地盘符路径。
- **四级 SPDX 许可证隔离**：[`skills.lock.json`](skills.lock.json) 将 [`scripts/third-party.txt`](scripts/third-party.txt) 中的 30 个上游包锁定至完整 40 位 Git Commit SHA 与稀疏检出路径，并按 `permissive`、`copyleft-isolated`、`source-available-external`、`unlicensed-external` 分层管理。

### 第二阶段：对比边际路由器与分层上下文切片（`CMR` — `router.py`, `collision.py`）

- **五字段 BM25F + 双语同义扩展 + 负向排斥**：将输入请求切分为英文词干、中文双字切分（CJK Bigrams）与双语领域同义词图，在五个长度归一化字段（`name`, `triggers`, `description`, `headings`, `collection`）上联合打分，并引入多词干互证因子 $\kappa(q, s)$（抑制长句中单动词多义误命中）与负向触发排斥项：
  $$S(q, s) = \kappa(q, s) \sum_{f \in \mathcal{C}} w_f \cdot \operatorname{BM25F}_f(q, s) + \lambda_{\text{phrase}} \Phi_{\text{phrase}}(q, s) - \gamma_{\text{neg}} \Psi_{\text{neg}}(q, s)$$
  标记为 `opt-in-persona` 的人设类技能在未被用户点名时自动施加抑制，确保日常研发与通讯分流零串扰。
- **边际区分度与三态决策**：根据前两名得分计算相对边际 $\Delta(q) = \frac{S_{(1)} - S_{(2)}}{\max(S_{(1)}, \varepsilon)}$，自动落入三类清晰动作：`route`（单技能精准激活）、`compose`（跨相邻域双技能协同激活）或 `abstain`（低于置信门槛时坦诚拒识，绝不强塞无关文档）。
- **两两冲突矩阵与 `L0–L2` 渐进披露**：`euporia collisions` 计算全量技能对之间的 IDF 加权重叠度 $J_{\text{idf}}(s_i, s_j)$，同时度量 `L0` 路由卡片、`L1` 激活手册（严格限制 `< 500` 行）与 `L2` 延后参考模板的三级上下文体积。

### 第三阶段：回执门禁执行与多客户端运行时（`RGE` — `receipts.py`, `linker.py`, `mcp_server.py`）

- **防篡改事务回执账本**：有状态操作遵循 `planned -> approved -> applied -> rolled_back | canceled` 状态机，通过 SHA-256 锁定 `(skill, action, target, summary, parameters)`。若未获人工批准，或批准后参数被悄悄篡改，运行时与技能脚本（如零依赖 [`outbox.js`](skills/connectors/communication-assistant/scripts/outbox.js)）均会直接拒绝执行。
- **跨客户端统一软链接 / 目录联接器**：`euporia link` 支持一键将校验通过的技能非破坏性地挂载到 Claude Code、Codex、Cursor、OpenCode 与 Gemini CLI 的全局或项目级目录。
- **零依赖双帧格式 Stdio MCP 服务**：`euporia mcp` 同时兼容换行分隔 JSON-RPC 2.0 与 `Content-Length` 头帧格式，向任意 MCP 客户端暴露 `euporia_route`、`euporia_inspect`、`euporia_audit`、`euporia_lock_status` 与 `euporia_stage_receipt`。

---

## 与主流 Agent 技能框架的横向对比

| 对比维度 | `anthropics/skills` | `obra/superpowers` | `garrytan/gstack` | 通用 `skills` 安装器 CLI | **Euporia** |
| --- | --- | --- | --- | --- | --- |
| **核心定位** | 官方示例技能与办公文档套件 | TDD、系统化调试与代码审查纪律 | 面向产品研发、QA 与发布的多角色工作流 | 跨目录克隆与复制外部技能仓库 | **可验证能力治理底座 + 9 个领域实战技能 + 30 个锁定上游包** |
| **供应链锁定粒度** | 单一上游仓库 | 单一上游仓库 | 单一上游仓库 | 分支引用或平面列表 | **本地技能 Merkle `tree_sha256` + 上游 40 位提交哈希与稀疏路径锁文件** |
| **许可证合规边界** | 混放 Apache-2.0 与源码受限目录 | 单一 MIT | 单一 MIT | 依赖人工自行甄别 | **四级 SPDX 策略自动分级隔离，杜绝传染性或无证代码混入主干** |
| **意图路由与防误触** | 依赖宿主模型扫描原始简介 | 全局引导常驻 + 简介扫描 | 角色化斜杠命令显式调用 | 标题与简介关键词检索 | **五字段 BM25F + 双语同义扩展 + 负向排斥 + 超纲自动拒识** |
| **副作用安全控制** | 提示词口头约束 | 测试先行流程约束 | 角色阶段审阅 | 部分工具提供安装前静态扫描 | **SHA-256 哈希封签的演练、批准、执行与回滚回执闭环** |
| **运行时依赖负担** | 各子技能独立依赖 | Shell / Markdown | TypeScript / Bun | Node.js 或 .NET 运行时 | **Python 3.10+ 标准库零依赖直跑 + 双协议栈 Stdio MCP** |

---

## 确定性评测与上下文压缩实测指标

以下数据均由 `PYTHONPATH=src python3 -m euporia eval` 与 `PYTHONPATH=src python3 -m euporia collisions` 基于 [`evals/routing_benchmark.json`](evals/routing_benchmark.json) 实测得出，可在本地亚秒级复现：

| 评测指标 | 平面词袋基线（Flat BoW） | **Euporia（`PTG + CMR + RGE`）** | 说明 |
| --- | ---: | ---: | --- |
| **中英双语正向路由 Recall@1**（27 条真实指令） | `74.1%` (`20 / 27`) | **`100.0%` (`27 / 27`)** | 完整覆盖 6 大能力域全部 9 个技能 |
| **平均首位边际区分度 $\bar{\Delta}$** | `0.440` | **`0.900`** | 与次优候选的分界清晰度提升 `2.05` 倍 |
| **超纲请求拒识准确率**（8 条无关领域干扰指令） | `0.0%` (`0 / 8`) | **`100.0%` (`8 / 8`)** | 有效抑制 `book`、`design`、`test` 等单动词多义误判 |
| **可选人设隔离度**（未点名时的职业/工程提问） | 误触发人设技能 | **完全隔离（`0` 次越界触发）** | 仅在用户明确点名时激活人设顾问 |
| **技能库两两冲突数（$J_{\text{idf}} \ge 0.30$）** | 未度量 | **`0` 对冲突**（最高 $J_{\text{idf}} = 0.045$） | 覆盖全部 $\binom{9}{2} = 36$ 组技能配对检查 |
| **对抗性恶意技能检出召回率**（5 类合成攻击样本） | 无防护 | **`100.0%` (`5 / 5`)** | 拦截越狱指令、`Bash(*)`、`curl\|sh`、SSH 私钥读取与密钥泄露 |
| **单轮典型上下文开销（`L0` 索引 + 激活 `L1`）** | `30,309` tokens（全量硬塞） | **`2,855` tokens**（节省 `90.6%`） | 实现 `10.62` 倍压缩（`1,567` tok `L0` + `1,288` tok 平均 `L1`） |

---

## 六大领域 9 个精选自研技能

[`skills/`](skills) 下每个技能均配备通过严格校验的 `SKILL.md`、含可运行示例的 `README.md` 以及统一规格的 `agents/openai.yaml`。完整触发细则见 [SKILL-INDEX.md](SKILL-INDEX.md)。

| 领域 | 技能名称 | 核心能力说明 | 执行治理模式 | 运行环境要求 |
| --- | --- | --- | --- | --- |
| `governance` | [euporia-steward](skills/governance/euporia-steward) | 自举治理管家：校验清单契约、执行供应链安全审计、核验 `skills.lock.json`、检查触发冲突、跨端挂载与生成审批回执 | `governance-gate` | Python 3.10+（标准库） |
| `engineering` | [project-hardness](skills/engineering/project-hardness) | 内置零依赖 `scripts/hardness.py` 静态解析 Python / JS / TS / PowerShell 模块依赖至 `.agent/`，计算反向爆炸半径并将模糊需求硬化为任务书 | `dry-run-first` | Python 3.10+（标准库） |
| `engineering` | [deepseek-mcp](skills/engineering/deepseek-mcp) | 零依赖本地只读 `deepseek_chat` Stdio MCP 辅助服务（提供 Python 与 Node 双实现），用于低成本批量摘要、翻译与改写 | `read-only-sidecar` | Python 3.10+ 或 Node 18+，`DEEPSEEK_API_KEY` |
| `workspace` | [workstation-maintenance](skills/workspace/workstation-maintenance) | 盘点 Windows 本地磁盘、按 100 项生成审批移动批次、通过目录联接（Junction）归整杂乱根目录，并支持按清单原位回滚 | `receipt-gated` | Windows, PowerShell 5.1+ |
| `connectors` | [communication-assistant](skills/connectors/communication-assistant) | 跨微信、WhatsApp、QQ、飞书与邮件提炼中文未读重点，通过零依赖 `scripts/outbox.js` 暂存带 SHA-256 封签的回复草稿，未批准严禁发送 | `receipt-gated` | Node.js 18.3+（标准库） |
| `connectors` | [feishu-bridge](skills/connectors/feishu-bridge) | 飞书 / Lark 路由规范：文档、知识库、多维表格、云盘与消息优先走官方 `lark-cli` API，仅纯网页表单回退浏览器自动化 | `api-first-dry-run` | `lark-cli` 1.0+ 与 `lark-*` 技能 |
| `media` | [literature-to-manga](skills/media/literature-to-manga) | 盘点与切分长篇小说、传记或历史文本（内置 3 个预处理脚本），产出改编评估、漫画设定圣经、分镜脚本与 JSONL 画面提示词包 | `artifact-pack` | Python 3.10+（PDF 可选 `pypdf`） |
| `media` | [wechat-video-channel-publish](skills/media/wechat-video-channel-publish) | 微信视频号本地 Playwright 发布工具：扫码登录、Cookie 校验、视频与封面上传、定时发布与草稿保存（派生自 MIT 代码，见[开源许可](#开源许可)） | `receipt-gated` | Node.js 20+ 与 Playwright Chromium |
| `personas` | [lidang-perspective](skills/personas/lidang-perspective) | 显式点名激活的路径规划顾问人设，提炼自公开资料中的心智模型与决策启发式，平时工程与通讯任务自动静默 | `opt-in-persona` | 纯 Markdown，零外部依赖 |

仓库跟踪文件中不包含任何个人机器路径。所有本地目录配置均来自被 Git 忽略的配置文件（如 `workstation-maintenance/config.json`）或环境变量（`COMMUNICATION_ASSISTANT_HOME`、`LARK_CLI`、`LITERATURE_BOOKS_DIR`、`SOCIAL_PUBLISH_DATA_DIR`、`EUPORIA_RECEIPTS_DIR`）。

---

## 30 个固定提交哈希的外部上游技能包

未修改的第三方优秀技能包（如 `anthropics/skills`、`obra/superpowers`、`garrytan/gstack`、`trailofbits/skills`、`affaan-m/ECC`、`larksuite/cli`、`shadcn-ui/ui` 等共 30 项）不再直接拷贝进本仓库，而是通过无 Blob 部分克隆与稀疏检出按需拉取至本地忽略目录 `./third_party/`：

```bash
# macOS / Linux 按需拉取指定上游包（精确检出固定提交哈希）
scripts/fetch-third-party.sh superpowers gstack lark-cli-skills

# Windows PowerShell 拉取指定上游包
.\scripts\fetch-third-party.ps1 superpowers, gstack

# 校验本地技能树哈希与上游锁定提交是否一致
PYTHONPATH=src python3 -m euporia lock --verify
```

完整来源考证、提交哈希比对方式及许可证说明见 [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md)。

---

## 60 秒快速上手

```bash
git clone https://github.com/appleweiping/Euporia.git
cd Euporia

# 可选：以可编辑模式注册 `euporia` 命令（零第三方依赖）
pip install -e . --no-build-isolation

# 运行清单严格校验、供应链静态审计与路由基准测试
PYTHONPATH=src python3 -m euporia validate --strict
PYTHONPATH=src python3 -m euporia audit --strict
PYTHONPATH=src python3 -m euporia eval

# 试路由任意中英文自然语言请求
PYTHONPATH=src python3 -m euporia route "帮我看下微信和飞书未读消息，先拟好回复存草稿箱别发出去"
PYTHONPATH=src python3 -m euporia route "check what modules break before editing router.py"
```

---

## 跨客户端软链接挂载与原生 Stdio MCP 接入

### 1. 一键挂载至 Claude Code、Codex、Cursor、OpenCode 或 Gemini CLI

```bash
# 先以只读演练模式预览即将创建的软链接 / 目录联接
PYTHONPATH=src python3 -m euporia link --agent claude --agent codex --dry-run

# 将全部 9 个已核验本地技能挂载到 ~/.claude/skills 与 ~/.codex/skills
PYTHONPATH=src python3 -m euporia link --agent claude --agent codex

# 仅将单个技能挂载到指定工程项目的 .cursor/skills 目录
PYTHONPATH=src python3 -m euporia link --agent cursor --skill project-hardness --project /path/to/app
```

### 2. 接入 Euporia 原生 Stdio MCP 服务

在 `.mcp.json`（Claude Code / Cursor）中添加如下配置，即可让 Agent 直接调用 `euporia_route`、`euporia_inspect`、`euporia_audit`、`euporia_lock_status` 与 `euporia_stage_receipt`：

```json
{
  "mcpServers": {
    "euporia": {
      "command": "python3",
      "args": ["-m", "euporia", "--root", "/absolute/path/to/Euporia", "mcp"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/Euporia/src"
      }
    }
  }
}
```

---

## 仓库目录结构

```text
Euporia/
├── src/euporia/                  # Python 3.10+ 零依赖能力治理核心引擎
│   ├── parser.py                 # SkillIR 编译器、YAML/相对指针解析与 Merkle 树哈希
│   ├── lockfile.py               # skills.lock.json 生成、篡改校验与 SPDX 许可证分层
│   ├── security.py               # 提示词越狱、Bash(*) 通配、远程管道、密钥与路径静态门禁
│   ├── router.py                 # 五字段 BM25F + 双语同义词图 + 负向排斥对比路由器
│   ├── collision.py              # 两两冲突矩阵与 L0-L2 渐进上下文压缩剖析器
│   ├── receipts.py               # SHA-256 封签的演练 -> 批准 -> 执行 -> 回滚事务账本
│   ├── linker.py                 # 支持 5 大主流客户端的软链接 / Windows Junction 挂载器
│   ├── evals.py                  # 确定性路由、拒识与对抗安全评测套件
│   ├── mcp_server.py             # 自适应双帧格式的 JSON-RPC 2.0 Stdio MCP 服务
│   └── cli.py                    # 统一命令行入口、终端导览与本地工作台服务器
├── skills/                       # 按 6 大能力域组织的 9 个精选自研技能
├── site/                         # 中英双语静态交互式演示工作台（`euporia studio`）
├── evals/routing_benchmark.json  # 双语正向路由与超纲拒识基准测试集
├── assets/euporia-framework.png  # 纯白底 PTG -> CMR -> RGE 系统架构图
├── scripts/                      # 外部锁定技能包的稀疏检出脚本（.sh 与 .ps1）
├── tools/                        # Markdown 相对链接与 #标题锚点校验器及兼容封装
├── tests/                        # 核心引擎、MCP 协议、回执与子技能完整单元测试
├── skills.lock.json              # 本地树哈希与上游 40 位提交锁文件
├── SKILL-INDEX.md                # 面向 Agent 与协作者的精简路由索引
└── THIRD_PARTY_SKILLS.md         # 30 个外部上游包的来源考证与许可证台账
```

---

## 质量门禁与持续集成

每次推送与 Pull Request 均通过 [`.github/workflows/quality.yml`](.github/workflows/quality.yml) 在 Ubuntu 与 Windows 环境自动执行全套检查：

```bash
PYTHONPATH=src python3 -m euporia validate --strict
PYTHONPATH=src python3 -m euporia audit --strict
PYTHONPATH=src python3 -m euporia lock --verify
PYTHONPATH=src python3 -m euporia collisions
PYTHONPATH=src python3 -m euporia eval
python3 tools/check_links.py
python3 -m unittest discover -s tests -p "test_*.py"
python3 -m unittest discover -s tools/tests -p "test_*.py"
```

---

## 开源许可

本仓库主体代码与原创技能采用 Apache-2.0 许可证（[LICENSE](LICENSE)），唯一下列派生子目录保留其上游 MIT 许可证：

- [`skills/media/wechat-video-channel-publish`](skills/media/wechat-video-channel-publish) 改编自 [puppyfront-web/social-publish-skills](https://github.com/puppyfront-web/social-publish-skills)（提交 `c8a46f6`，MIT）中的微信视频号部分，保留其独立 [LICENSE](skills/media/wechat-video-channel-publish/LICENSE)（MIT），并在 [THIRD_PARTY_NOTICES.md](skills/media/wechat-video-channel-publish/THIRD_PARTY_NOTICES.md) 中逐文件注明上游来源以及 `puppeteer-extra`（`src/stealth.min.js`）与 `dreammis/social-auto-upload` 的 MIT 声明。

未经修改的外部第三方技能保留各自上游许可证，不在本仓库内分发；详见 [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md)。
