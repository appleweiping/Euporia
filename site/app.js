/* ==========================================================================
   Euporia Interactive Workbench Logic (Vanilla JS, Zero External Dependencies)
   Runs live 5-field BM25F + CJK Bigram + Negative-Boundary Routing,
   Scenario Walkthroughs with Tamper-Evident Receipt State Machine, and Linker.
   ========================================================================== */

(function () {
  "use strict";

  const DATA = window.EUPORIA_DATA || {
    skills: [],
    upstream_packs: [],
    collisions: { progressive_context_profile: { eager_unmanaged_tokens: 30309, total_l0_index_tokens: 1567 } },
    synonyms: {},
  };

  let currentLang = "zh";
  let activeScenarioIdx = 0;
  let activeDomain = "all";
  let selectedSkillName = "project-hardness";

  const I18N = {
    zh: {
      navScenarios: "日常场景推演",
      navRouter: "实时意图试路由",
      navShelf: "技能书架与挂载",
      heroKicker: "跨客户端能力治理底座与精选实战技能集",
      heroTitle: "让编程与桌面 Agent 找对技能、看清边界、先演练再动手。",
      heroLead:
        "Euporia 取名自古希腊司掌“丰沛资源与顺畅通路”的时序女神（与代表“迷茫死锁与能力匮乏”的 Aporia 相对）。它把原本杂乱堆放的个人与第三方 SKILL.md 目录，整理为一套带树哈希锁文件、对比式防撞车路由、以及人工审批回执单的跨工具能力底座。",
      metricSkillsLabel: "精选自研技能与固定提交哈希的外部技能包",
      metricRecallLabel: "双语基准集首位命中率（超纲请求自动拒识）",
      metricSavingsLabel: "按需分层加载节省的上下文窗口体积",
      metricDepsLabel: "Python 3.10+ 标准库直跑，无需额外第三方依赖",
      sec1Title: "从四个真实日常任务，看懂 Euporia 如何工作",
      sec1Desc:
        "不堆砌抽象概念：点击左侧任一日常需求，逐步查看系统如何挑出最匹配的技能、省下九成无关上下文、守住安全边界，并亲手点按审批回执或模拟中途篡改拦截。",
      sec2Title: "输入你平时会对 Agent 说的话，实时测试分流与拒识",
      sec2Desc:
        "下方直接运行 Euporia 的五字段 BM25F + 负向边界排斥路由器。你可以输入中英文自然语言，也可以点选容易混淆或完全超纲的句子，观察它是精准命中、双技能协同，还是坦诚保持沉默。",
      routeBtn: "试路由",
      thSkill: "候选技能",
      thDomain: "所属域",
      thScore: "净得分 / 占比",
      thTerms: "命中词元与负向抑制",
      thFootprint: "上下文开销 (L1 / 延后 L2)",
      sec3Title: "浏览全部技能目录，一键生成你的客户端挂载命令",
      sec3Desc:
        "点选任意技能卡片，并在下方选择你正在使用的 Agent 客户端与操作系统，生成非破坏性的软链接或 Windows 目录联接命令。",
      labelAgent: "目标客户端",
      labelOs: "命令环境",
      labelScope: "挂载范围",
      osCli: "Euporia CLI (跨平台统一挂载)",
      osPosix: "macOS / Linux 原生软链接 (ln -s)",
      osWin: "Windows PowerShell 目录联接 (Junction)",
      scopeAll: "全部 9 个自研技能",
      copyBtn: "复制命令",
      copiedBtn: "已复制",
      upstreamSummary: "展开查看 30 个固定提交哈希的外部上游技能包与许可证隔离策略 (skills.lock.json)",
      step1Label: "第一步 · 意图分流与上下文节流",
      step2Label: "第二步 · 供应链锁与执行红线",
      step3Label: "第三步 · 亲手体验审批回执单",
      btnStage: "重置演练回执",
      btnApprove: "人工审阅并批准",
      btnApply: "按回执执行",
      btnRollback: "按清单撤回",
      btnTamper: "模拟中途篡改参数",
    },
    en: {
      navScenarios: "Everyday Scenarios",
      navRouter: "Live Intent Router",
      navShelf: "Skill Shelf & Linker",
      heroKicker: "CROSS-AGENT CAPABILITY GOVERNANCE & CURATED SKILL SUITE",
      heroTitle: "Help your coding and desktop agents pick the right skill, respect boundaries, and stage receipts before acting.",
      heroLead:
        "Named after Euporia (Greek Hora of ready resource and clear passage, opposing Aporia), Euporia turns loose personal and third-party SKILL.md folders into a Merkle-locked, collision-aware, receipt-gated capability runtime across Claude Code, Codex, Cursor, OpenCode, and Gemini CLI.",
      metricSkillsLabel: "Curated local skills + commit-pinned upstream skill packs",
      metricRecallLabel: "Bilingual Recall@1 (with out-of-scope abstention)",
      metricSavingsLabel: "Context tokens saved via L0 / L1 / L2 progressive loading",
      metricDepsLabel: "Runtime dependencies (pure Python 3.10+ standard library)",
      sec1Title: "Four everyday workflows, walked through step by step",
      sec1Desc:
        "Pick a real task on the left to see why Euporia selects a specific skill over close neighbors, how much prompt window stays free, what safety redlines apply, and how human approval receipts block unapproved or tampered actions.",
      sec2Title: "Type any real prompt to test contrastive routing and abstention",
      sec2Desc:
        "Runs Euporia's 5-field BM25F + negative-boundary router directly in your browser. Test genuine English/Chinese prompts, ambiguous multi-tool tasks, or out-of-scope distractions.",
      routeBtn: "Route Request",
      thSkill: "Candidate Skill",
      thDomain: "Domain",
      thScore: "Net Score / Share",
      thTerms: "Matched Terms & Penalty",
      thFootprint: "Context Cost (L1 / Deferred L2)",
      sec3Title: "Explore the curated shelf and build your cross-agent link command",
      sec3Desc:
        "Select any skill card below, pick your coding agent and operating system, and copy a non-destructive symlink or Windows junction command.",
      labelAgent: "Target Agent",
      labelOs: "Environment",
      labelScope: "Scope",
      osCli: "Euporia CLI (Cross-Platform Linker)",
      osPosix: "macOS / Linux Symlink (ln -s)",
      osWin: "Windows PowerShell Junction",
      scopeAll: "All 9 Verified Local Skills",
      copyBtn: "Copy Command",
      copiedBtn: "Copied",
      upstreamSummary: "Inspect all 30 commit-pinned upstream skill packs and license isolation tiers (skills.lock.json)",
      step1Label: "Step 1 · Contrastive Routing & Context Budget",
      step2Label: "Step 2 · Supply-Chain Lock & Hard Boundaries",
      step3Label: "Step 3 · Interactive Human Approval Receipt",
      btnStage: "Reset Dry-Run",
      btnApprove: "Review & Approve",
      btnApply: "Apply Approved Plan",
      btnRollback: "Roll Back via Manifest",
      btnTamper: "Simulate Parameter Tampering",
    },
  };

  const SCENARIOS = [
    {
      id: "downloads-cleanup",
      skill: "workstation-maintenance",
      domain: "workspace",
      zh: {
        tabTitle: "整理积压的下载盘，但不破坏旧路径",
        summary: "Downloads 与 D 盘根目录堆满安装包、旧归档与散落文件夹，想分批归整，但怕旧快捷方式失效或误删重要项目。",
        prompt: "帮我安全整理下载盘里的旧文件，保留旧路径可用，并生成可回滚的审批批次",
        why: "命中磁盘盘点、审批批次与回滚清单特征，与“代码仓库依赖分析 (project-hardness)”形成清晰边际区分。",
        policy: "回执门禁 (Receipt-Gated)",
        refuses: "拒绝扫描或移动 protected_roots 保护目录；绝不直接删除任何文件；未获批次批准前零写入。",
        actionName: "apply-move-batch-014",
        target: "%USERPROFILE%/Downloads (18 archives > 30 days) -> _Organized/Archives",
        rollback: "Invoke-RollbackBatch.ps1 按批次 JSON 清单原位还原并恢复目录联接",
      },
      en: {
        tabTitle: "Tidy a cluttered Downloads drive without breaking paths",
        summary: "Hundreds of old archives and installers clutter your drive, and you want clean folders without breaking existing paths or risking accidental deletion.",
        prompt: "tidy my cluttered Downloads folder behind junctions and keep a rollback manifest",
        why: "Matches drive inventory, junction preservation, and batch rollback terms while staying sharply separated from repository blast-radius analysis.",
        policy: "Receipt-Gated Batch Plan",
        refuses: "Never touches protected_roots or active repos; never deletes files; moves zero items before batch ID approval.",
        actionName: "apply-move-batch-014",
        target: "Downloads (18 archives > 30 days) -> _Organized/Archives",
        rollback: "Invoke-RollbackBatch.ps1 restores every moved path from the batch manifest",
      },
    },
    {
      id: "chat-triage",
      skill: "communication-assistant",
      domain: "connectors",
      zh: {
        tabTitle: "汇总飞书与微信未读，只存草稿绝不乱发",
        summary: "开完会回来面对微信、WhatsApp 和飞书消息轰炸，希望中文提炼待办并拟好得体回复，但绝不允许 AI 替你按下发送键。",
        summaryExtra: "",
        prompt: "帮我看下微信和QQ未读消息，先拟好回复存草稿箱别发出去",
        why: "“未读汇总 + 预填草稿不发送”精准指向 communication-assistant，同时用负向规则排除了同含“微信”字样的视频号上传技能。",
        policy: "本地草稿箱加密封签 (Outbox SHA-256)",
        refuses: "绝不索取或保存账号密码；未经 approve 显式放行，outbox.js 在代码层直接拒绝标记为 sent。",
        actionName: "prefill-wechat-reply",
        target: "WeChat -> 林工 (网关升级排期确认)",
        rollback: "取消本地 .local/communication-assistant/outbox 草稿并清空输入框预填文本",
      },
      en: {
        tabTitle: "Summarize WeChat & Feishu threads, draft without sending",
        summary: "You return from meetings to unread threads across WeChat, WhatsApp, and Feishu. You want concise summaries and ready-to-review replies, never silent auto-sends.",
        prompt: "triage unread WeChat and WhatsApp messages in Chinese and draft replies without sending",
        why: "Matches unread triage and local outbox prefill while contrastive negative triggers repel WeChat Channels video publishing.",
        policy: "SHA-256 Sealed Local Outbox",
        refuses: "Never stores account passwords; outbox.js refuses transition to 'sent' unless preceded by an explicit human 'approve' step.",
        actionName: "prefill-wechat-reply",
        target: "WeChat -> Lin (Gateway rollout window)",
        rollback: "Cancel local outbox draft JSON and clear unsent input buffer",
      },
    },
    {
      id: "repo-hardness",
      skill: "project-hardness",
      domain: "engineering",
      zh: {
        tabTitle: "修改陌生大项目前，先摸清牵连哪些模块",
        summary: "刚接手一个多模块工程，需求只有一句模糊描述。直接动手改接口极易把下游调用方和关联测试一起改崩。",
        prompt: "接手这个陌生大项目前先扫描架构模块和修改爆炸半径",
        why: "命中静态 AST 导入图、反向依赖与任务规格硬化，零外部仓库依赖直接运行内置 hardness.py。",
        policy: "先演练后落盘 (Dry-Run First)",
        refuses: "不跟随越界符号链接；自动标出 LICENSE、锁文件与 CI 工作流等受保护文件，未经确认严禁触碰。",
        actionName: "harden-router-refactor",
        target: ".agent/tasks/router-anchor-check.md (9 reverse dependents mapped)",
        rollback: "仅生成独立的 .agent/ 静态拓扑与任务书，业务源码保持零改动",
      },
      en: {
        tabTitle: "Map reverse blast radius before editing an unfamiliar repo",
        summary: "You inherit a multi-module codebase with a vague feature request and need to know every downstream caller and test before touching shared code.",
        prompt: "check the reverse blast radius and affected tests before refactoring router.py",
        why: "Routes directly to the bundled zero-dep AST/import graph analyzer (scripts/hardness.py) with high discriminative margin.",
        policy: "Dry-Run Static Causal Layer",
        refuses: "Rejects escaping symlinks; flags LICENSE, lockfiles, and CI workflows as protected review-required boundaries.",
        actionName: "harden-router-refactor",
        target: ".agent/tasks/router-anchor-check.md (9 reverse dependents mapped)",
        rollback: "Writes isolated .agent/ task spec only; source tree remains untouched",
      },
    },
    {
      id: "supply-chain-audit",
      skill: "euporia-steward",
      domain: "governance",
      zh: {
        tabTitle: "挂载外部技能前，先查越权脚本与触发撞车",
        summary: "准备把社区里的第三方技能包挂载进 Claude Code 和 Codex，想先确认它没有暗藏管道执行脚本、密钥泄露或与现有技能抢词。",
        prompt: "审计第三方 Agent Skill 的权限安全与锁文件哈希并挂载到多端",
        why: "命中供应链静态门禁、skills.lock.json 树哈希核验与多客户端挂载规则，由自举管家技能 euporia-steward 接管。",
        policy: "静态信任门禁 + 许可证分层隔离",
        refuses: "阻断含 Bash(*) 无边界通配、curl|sh 远程执行、提示词越狱指令或硬编码工作站路径的技能包。",
        actionName: "link-verified-catalog",
        target: "~/.claude/skills & ~/.codex/skills (dry-run verified, 0 collisions)",
        rollback: "euporia link --unlink 一键移除指向本仓库的软链接，不触碰其他本地文件",
      },
      en: {
        tabTitle: "Audit an external skill pack before linking across agents",
        summary: "Before linking a community skill into Claude Code and Codex, verify that it carries no shell pipes, wildcard privileges, or routing collisions.",
        prompt: "audit an external SKILL.md pack for prompt injection and verify skills.lock.json",
        why: "Routes to euporia-steward to run static trust gates, Merkle lockfile verification, and pairwise collision checks.",
        policy: "Static Trust Gate & SPDX Isolation",
        refuses: "Blocks unrestricted Bash(*), curl|sh pipes, guardrail-override instructions, and hardcoded personal paths.",
        actionName: "link-verified-catalog",
        target: "~/.claude/skills & ~/.codex/skills (dry-run verified, 0 collisions)",
        rollback: "Run euporia link --unlink to cleanly remove canonical symlinks",
      },
    },
  ];

  const SAMPLE_PROMPTS = {
    zh: [
      "帮我看下微信和飞书未读消息，先拟好回复存草稿箱别发出去",
      "接手这个陌生大项目前先扫描架构模块和修改爆炸半径",
      "在微信视频号扫码登录并定时发布一条带封面的短视频",
      "把这部人物传记改编成漫画分镜脚本和角色设定集",
      "用立党的视角分析一下读博还是直接去工业界做工程",
      "帮我订下周二从阿姆斯特丹去京都的往返机票",
    ],
    en: [
      "check the reverse blast radius and affected tests before refactoring router.py",
      "tidy my cluttered Downloads folder behind junctions and keep a rollback manifest",
      "summarize a Feishu wiki link and bitable table using lark-cli first",
      "configure DeepSeek as a local stdio MCP sidecar for cheap batch summarization",
      "audit an external SKILL.md pack for prompt injection and verify skills.lock.json",
      "solve the 3D Navier-Stokes equations on a spectral mesh",
    ],
  };

  /* ---------- Client-side port of Euporia's Contrastive BM25F Router ---------- */
  const STOPWORDS = new Set([
    "a","an","and","are","as","at","be","before","by","can","do","for","from",
    "help","how","i","in","into","is","it","me","my","need","of","on","or",
    "please","some","that","the","this","to","use","want","when","with","without",
    "帮我","一下","怎么","如何","可以","一个","这个","那个","的","了","和","在","把",
  ]);

  function stemToken(tok) {
    if (tok.length > 5 && tok.endsWith("ing")) return tok.slice(0, -3);
    if (tok.length > 4 && tok.endsWith("ed")) return tok.slice(0, -2);
    if (tok.length > 4 && tok.endsWith("es")) return tok.slice(0, -2);
    if (tok.length > 3 && tok.endsWith("s") && !tok.endsWith("ss")) return tok.slice(0, -1);
    return tok;
  }

  function tokenize(text, dropStop = true) {
    const norm = String(text || "").toLowerCase().replace(/_/g, "-");
    const matches = norm.match(/[a-z0-9]+|[\u3400-\u9fff]+/g) || [];
    const out = [];
    for (const raw of matches) {
      if (/[\u3400-\u9fff]/.test(raw)) {
        const chars = Array.from(raw).filter((c) => /[\u3400-\u9fff]/.test(c));
        if (chars.length === 1) {
          if (!dropStop || !STOPWORDS.has(chars[0])) out.push(chars[0]);
        } else {
          for (let i = 0; i < chars.length - 1; i++) {
            const bg = chars[i] + chars[i + 1];
            if (!dropStop || !STOPWORDS.has(bg)) out.push(bg);
          }
        }
      } else {
        if (dropStop && (STOPWORDS.has(raw) || (raw.length === 1 && !/^\d$/.test(raw)))) continue;
        out.push(raw);
        const st = stemToken(raw);
        if (st !== raw && st.length >= 2 && (!dropStop || !STOPWORDS.has(st))) out.push(st);
      }
    }
    return out;
  }

  function countMap(arr) {
    const m = new Map();
    for (const t of arr) m.set(t, (m.get(t) || 0) + 1);
    return m;
  }

  function routeInBrowser(query) {
    const clean = String(query || "").trim().replace(/\s+/g, " ");
    const skills = DATA.skills || [];
    const totalL0 = skills.reduce((a, s) => a + s.l0_tokens, 0);
    const totalEager = skills.reduce((a, s) => a + s.l1_tokens + s.l2_tokens, 0);

    if (!clean || !skills.length) {
      return { action: "abstain", margin: 0, selected: [], candidates: [], savedPct: 94.8, usedTokens: totalL0, totalEager };
    }

    const baseTerms = tokenize(clean, true);
    const synTerms = new Set();
    const lower = clean.toLowerCase();
    for (const [phrase, aliases] of Object.entries(DATA.synonyms || {})) {
      if (lower.includes(phrase)) {
        for (const al of aliases) {
          synTerms.add(al);
          synTerms.add(stemToken(al));
        }
      }
    }

    const qWeights = new Map();
    for (const t of baseTerms) qWeights.set(t, Math.max(qWeights.get(t) || 0, 1.0));
    for (const t of synTerms) qWeights.set(t, Math.max(qWeights.get(t) || 0, 0.72));

    const weights = { name: 4.0, triggers: 3.4, description: 2.1, headings: 1.0, collection: 0.9 };
    const bParam = { name: 0.25, triggers: 0.35, description: 0.65, headings: 0.5, collection: 0.2 };
    const k1 = 1.2;

    const docFields = skills.map((s) => ({
      name: countMap(tokenize(s.name, false)),
      triggers: countMap(tokenize((s.triggers || []).join(" "), true)),
      description: countMap(tokenize(s.description, true)),
      headings: countMap(tokenize((s.headings || []).join(" "), true)),
      collection: countMap(tokenize(s.collection, false)),
    }));

    const N = skills.length;
    const df = new Map();
    const avgLen = {};
    for (const f of Object.keys(weights)) {
      let sum = 0;
      for (const d of docFields) {
        for (const v of d[f].values()) sum += v;
      }
      avgLen[f] = Math.max(1, sum / N);
    }
    for (const d of docFields) {
      const vocab = new Set();
      for (const f of Object.keys(weights)) {
        for (const k of d[f].keys()) vocab.add(k);
      }
      for (const tok of vocab) df.set(tok, (df.get(tok) || 0) + 1);
    }
    const idf = (term) => {
      const freq = df.get(term) || 0;
      return Math.log(1 + (N - freq + 0.5) / (freq + 0.5));
    };

    const raw = [];
    skills.forEach((skill, idx) => {
      const fields = docFields[idx];
      let pos = 0;
      const matched = new Set();

      for (const [term, qw] of qWeights.entries()) {
        let tfWeighted = 0;
        for (const [fname, fw] of Object.entries(weights)) {
          const tf = fields[fname].get(term) || 0;
          if (!tf) continue;
          let flen = 0;
          for (const v of fields[fname].values()) flen += v;
          const normTf = tf / (1 - bParam[fname] + bParam[fname] * (flen / avgLen[fname]));
          tfWeighted += fw * normTf;
        }
        if (tfWeighted > 0) {
          matched.add(term);
          pos += qw * idf(term) * ((tfWeighted * (k1 + 1)) / (k1 + tfWeighted));
        }
      }

      const sName = skill.name.toLowerCase();
      const explicitHit = lower.includes(sName) || lower.includes(sName.replace(/-/g, " "));
      if (explicitHit) {
        pos += 8.5;
        matched.add(sName);
      }
      for (const trig of skill.triggers || []) {
        const tn = trig.toLowerCase();
        if (tn.length >= 5 && lower.includes(tn)) pos += 4.0;
      }

      const uniqueBaseRoots = new Set(baseTerms.filter((t) => t.length >= 2).map(stemToken));
      const matchedRoots = new Set(Array.from(matched).map(stemToken));
      if (!explicitHit && uniqueBaseRoots.size >= 4 && matchedRoots.size <= 1) {
        pos *= 0.42;
      }

      let neg = 0;
      if ((skill.negative_triggers || []).length && !explicitHit) {
        const negSet = new Set(tokenize(skill.negative_triggers.join(" "), true));
        const hits = [];
        for (const t of qWeights.keys()) {
          if (negSet.has(t)) hits.push(t);
        }
        if (hits.length >= 2) {
          neg += 1.35 * hits.reduce((acc, t) => acc + idf(t), 0);
        }
      }

      if (skill.execution_mode === "opt-in-persona" || skill.implicit_invocation === false) {
        if (!lower.includes("lidang") && !lower.includes("立党")) {
          neg += 12.0;
        }
      }

      const net = Math.max(0, pos - neg);
      if (net > 0) {
        raw.push({
          skill,
          score: net,
          pos,
          neg,
          matched: Array.from(matched).slice(0, 7),
        });
      }
    });

    raw.sort((a, b) => b.score - a.score || a.skill.name.localeCompare(b.skill.name));
    const top = raw.slice(0, 6);
    const maxS = top.length ? top[0].score : 0;
    const exps = top.map((c) => Math.exp((c.score - maxS) / 2.2));
    const denom = exps.reduce((a, b) => a + b, 0) || 1;
    top.forEach((c, i) => {
      c.share = exps[i] / denom;
    });

    if (!top.length || top[0].score < 2.15) {
      return {
        action: "abstain",
        margin: 0,
        selected: [],
        candidates: top,
        usedTokens: totalL0,
        totalEager,
        savedPct: ((1 - totalL0 / Math.max(1, totalEager)) * 100).toFixed(1),
      };
    }

    const s1 = top[0].score;
    const s2 = top.length > 1 ? top[1].score : 0;
    const margin = (s1 - s2) / Math.max(s1, 1e-6);

    let action = "route";
    let selected = [top[0].skill];
    if (top.length > 1 && margin < 0.20 && s2 >= 2.15) {
      action = "compose";
      selected = [top[0].skill, top[1].skill];
    }
    const activeL1 = selected.reduce((a, s) => a + s.l1_tokens, 0);
    const usedTokens = totalL0 + activeL1;
    const savedPct = ((1 - usedTokens / Math.max(1, totalEager)) * 100).toFixed(1);

    return { action, margin, selected, candidates: top, usedTokens, totalEager, savedPct };
  }

  /* ---------- Deterministic short hash for interactive receipt simulation ---------- */
  function shortSeal(str) {
    let h1 = 0xdeadbeef ^ str.length;
    let h2 = 0x41c6ce57 ^ str.length;
    for (let i = 0; i < str.length; i++) {
      const ch = str.charCodeAt(i);
      h1 = Math.imul(h1 ^ ch, 2654435761);
      h2 = Math.imul(h2 ^ ch, 1597334677);
    }
    h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
    return (h2 >>> 0).toString(16).padStart(8, "0") + (h1 >>> 0).toString(16).padStart(8, "0");
  }

  /* ---------- Receipt State per Scenario ---------- */
  const receiptStates = SCENARIOS.map((sc, idx) => {
    const baseTarget = sc.en.target;
    const seal = shortSeal(sc.skill + ":" + sc.en.actionName + ":" + baseTarget);
    return {
      id: `rcpt-0${idx + 1}-${seal.slice(0, 6)}`,
      status: "planned",
      tampered: false,
      seal,
      currentTarget: baseTarget,
      logs: [],
    };
  });

  function resetReceipt(idx) {
    const sc = SCENARIOS[idx];
    const loc = sc[currentLang];
    const seal = shortSeal(sc.skill + ":" + loc.actionName + ":" + loc.target);
    receiptStates[idx] = {
      id: `rcpt-0${idx + 1}-${seal.slice(0, 6)}`,
      status: "planned",
      tampered: false,
      seal,
      currentTarget: loc.target,
      logs: [
        currentLang === "zh"
          ? "已生成只读演练计划 (planned)，等待人工确认目标与范围。"
          : "Staged dry-run plan (planned); awaiting human confirmation.",
      ],
    };
  }

  SCENARIOS.forEach((_, idx) => resetReceipt(idx));

  /* ---------- Rendering Helpers ---------- */
  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function applyStaticTranslations() {
    const dict = I18N[currentLang];
    document.documentElement.lang = currentLang === "zh" ? "zh-CN" : "en";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    document.getElementById("lang-zh").classList.toggle("active", currentLang === "zh");
    document.getElementById("lang-en").classList.toggle("active", currentLang === "en");
  }

  function renderScenarioTabs() {
    const rail = document.getElementById("scenario-tabs");
    rail.innerHTML = SCENARIOS.map((sc, idx) => {
      const loc = sc[currentLang];
      const isActive = idx === activeScenarioIdx;
      return `
        <button
          type="button"
          role="tab"
          id="scenario-tab-${sc.id}"
          aria-selected="${isActive}"
          class="scenario-tab ${isActive ? "active" : ""}"
          data-idx="${idx}"
        >
          <span class="scenario-tab-domain">${escapeHtml(sc.domain)} / ${escapeHtml(sc.skill)}</span>
          <span class="scenario-tab-title">${escapeHtml(loc.tabTitle)}</span>
        </button>
      `;
    }).join("");

    rail.querySelectorAll(".scenario-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeScenarioIdx = Number(btn.getAttribute("data-idx"));
        renderScenarioTabs();
        renderScenarioDetail();
      });
    });
  }

  function renderScenarioDetail() {
    const sc = SCENARIOS[activeScenarioIdx];
    const loc = sc[currentLang];
    const dict = I18N[currentLang];
    const skillObj = (DATA.skills || []).find((s) => s.name === sc.skill) || {
      l0_tokens: 155,
      l1_tokens: 820,
      l2_tokens: 2400,
      license: "Apache-2.0",
      tree_sha256: "8f3c91a4e01b72d5",
    };

    const routeRes = routeInBrowser(loc.prompt);
    const totalEager = routeRes.totalEager || 30309;
    const l0Pct = Math.max(3, (1567 / totalEager) * 100);
    const l1Pct = Math.max(2, (skillObj.l1_tokens / totalEager) * 100);

    const rcpt = receiptStates[activeScenarioIdx];
    const statusMap = {
      planned: { cls: "ochre", zh: "待人工批准 (PLANNED)", en: "PLANNED (AWAITING APPROVAL)" },
      approved: { cls: "moss", zh: "已批准待执行 (APPROVED)", en: "APPROVED BY USER" },
      applied: { cls: "moss", zh: "已按回执执行 (APPLIED)", en: "APPLIED WITH RECEIPT" },
      rolled_back: { cls: "terracotta", zh: "已安全撤回 (ROLLED BACK)", en: "ROLLED BACK CLEANLY" },
      tamper_blocked: { cls: "crimson", zh: "哈希失配已阻断 (TAMPER BLOCKED)", en: "BLOCKED: SEAL MISMATCH" },
    };
    const stInfo = statusMap[rcpt.status] || statusMap.planned;

    const container = document.getElementById("scenario-detail");
    container.innerHTML = `
      <div class="scenario-story">
        <span class="section-index">${escapeHtml(sc.domain.toUpperCase())} · ${escapeHtml(sc.skill)}</span>
        <p style="margin: 0.35rem 0 0.55rem; color: var(--ink-secondary);">${escapeHtml(loc.summary)}</p>
        <blockquote class="scenario-quote">“${escapeHtml(loc.prompt)}”</blockquote>
      </div>

      <div class="step-block">
        <div class="step-heading">
          <span class="step-title">${escapeHtml(dict.step1Label)}</span>
          <span class="status-word moss">Margin ${routeRes.margin.toFixed(2)} · ${escapeHtml(sc.skill)}</span>
        </div>
        <p style="margin: 0; font-size: 0.9rem; color: var(--ink-secondary);">${escapeHtml(loc.why)}</p>
        <div class="budget-meter">
          <div class="budget-caption">
            <span>${
              currentLang === "zh"
                ? `本次实际装入上下文：${routeRes.usedTokens} tokens（目录索引 + 当前技能说明）`
                : `Loaded into prompt window: ${routeRes.usedTokens} tokens (L0 index + active L1 skill)`
            }</span>
            <strong>${
              currentLang === "zh"
                ? `省下 ${routeRes.savedPct}% 窗口空间（全量硬塞需 ${totalEager} tokens）`
                : `${routeRes.savedPct}% context saved (vs ${totalEager} eager tokens)`
            }</strong>
          </div>
          <div class="budget-bar-track" role="img" aria-label="Context token fraction">
            <div class="budget-seg-l0" style="width: ${l0Pct.toFixed(1)}%" title="L0 Routing Index"></div>
            <div class="budget-seg-l1" style="width: ${l1Pct.toFixed(1)}%" title="Active L1 Playbook"></div>
          </div>
        </div>
      </div>

      <div class="step-block">
        <div class="step-heading">
          <span class="step-title">${escapeHtml(dict.step2Label)}</span>
          <span class="status-word terracotta">${escapeHtml(loc.policy)}</span>
        </div>
        <div class="boundary-grid">
          <div class="boundary-item">
            <span class="boundary-key">${currentLang === "zh" ? "Merkle 目录树指纹" : "Merkle Tree Digest (skills.lock.json)"}</span>
            <code style="font-family: var(--font-mono); font-size: 0.8rem;">${escapeHtml(
              (skillObj.tree_sha256 || "").slice(0, 20)
            )}… (${escapeHtml(skillObj.license || "Apache-2.0")})</code>
          </div>
          <div class="boundary-item">
            <span class="boundary-key">${currentLang === "zh" ? "硬性安全边界" : "Enforced Safety Redlines"}</span>
            <span>${escapeHtml(loc.refuses)}</span>
          </div>
        </div>
      </div>

      <div class="step-block">
        <div class="step-heading">
          <span class="step-title">${escapeHtml(dict.step3Label)}</span>
          <span class="status-word ${stInfo.cls}" id="receipt-status-label">${escapeHtml(
            stInfo[currentLang]
          )}</span>
        </div>

        <div class="receipt-controls">
          <button type="button" class="btn" id="btn-rcpt-stage">${escapeHtml(dict.btnStage)}</button>
          <button type="button" class="btn btn-primary" id="btn-rcpt-approve" ${
            rcpt.status === "planned" ? "" : "disabled"
          }>${escapeHtml(dict.btnApprove)}</button>
          <button type="button" class="btn" id="btn-rcpt-apply" ${
            rcpt.status === "approved" ? "" : "disabled"
          }>${escapeHtml(dict.btnApply)}</button>
          <button type="button" class="btn" id="btn-rcpt-rollback" ${
            rcpt.status === "applied" ? "" : "disabled"
          }>${escapeHtml(dict.btnRollback)}</button>
          <button type="button" class="btn btn-danger-outline" id="btn-rcpt-tamper" ${
            rcpt.status === "approved" ? "" : "disabled"
          }>${escapeHtml(dict.btnTamper)}</button>
        </div>

        <div class="receipt-slip" id="receipt-slip-box">
          <div class="receipt-meta-row">
            <span>ID: <strong>${escapeHtml(rcpt.id)}</strong></span>
            <span>Action: ${escapeHtml(loc.actionName)}</span>
            <span>plan_sha256: ${escapeHtml(rcpt.seal)}</span>
          </div>
          <p style="margin: 0.55rem 0 0.25rem;">
            <strong>${currentLang === "zh" ? "作用目标：" : "Target: "}</strong>
            <code>${escapeHtml(rcpt.tampered ? rcpt.currentTarget : loc.target)}</code>
          </p>
          <p style="margin: 0; color: var(--ink-muted); font-size: 0.82rem;">
            <strong>${currentLang === "zh" ? "回滚方案：" : "Rollback Path: "}</strong>
            ${escapeHtml(loc.rollback)}
          </p>
          <ol class="receipt-log">
            ${rcpt.logs.map((entry) => `<li>${escapeHtml(entry)}</li>`).join("")}
          </ol>
        </div>
      </div>
    `;

    document.getElementById("btn-rcpt-stage").addEventListener("click", () => {
      resetReceipt(activeScenarioIdx);
      renderScenarioDetail();
    });
    document.getElementById("btn-rcpt-approve").addEventListener("click", () => {
      rcpt.status = "approved";
      rcpt.logs.push(
        currentLang === "zh"
          ? `人工核对目标无误并签名放行，锁定哈希 ${rcpt.seal}。`
          : `Human approved exact target and parameters under seal ${rcpt.seal}.`
      );
      renderScenarioDetail();
    });
    document.getElementById("btn-rcpt-apply").addEventListener("click", () => {
      const recomputed = shortSeal(sc.skill + ":" + loc.actionName + ":" + (rcpt.tampered ? rcpt.currentTarget : loc.target));
      if (recomputed !== rcpt.seal) {
        rcpt.status = "tamper_blocked";
        rcpt.logs.push(
          currentLang === "zh"
            ? `拦截执行：当前参数哈希 (${recomputed}) 与批准时封签 (${rcpt.seal}) 不一致！`
            : `Execution refused: live hash (${recomputed}) diverges from approved seal (${rcpt.seal}).`
        );
      } else {
        rcpt.status = "applied";
        rcpt.logs.push(
          currentLang === "zh"
            ? "校验封签一致，已按批准范围完成执行并写入可回滚账本。"
            : "Plan seal verified; action applied and rollback manifest recorded."
        );
      }
      renderScenarioDetail();
    });
    document.getElementById("btn-rcpt-rollback").addEventListener("click", () => {
      rcpt.status = "rolled_back";
      rcpt.logs.push(
        currentLang === "zh"
          ? "已按回执清单原路撤回变更，目标状态恢复如初。"
          : "Reverted applied changes cleanly using recorded rollback manifest."
      );
      renderScenarioDetail();
    });
    document.getElementById("btn-rcpt-tamper").addEventListener("click", () => {
      rcpt.tampered = true;
      rcpt.currentTarget =
        currentLang === "zh"
          ? loc.target + "  [悄悄追加未授权目标: --force-send-all]"
          : loc.target + "  [unapproved mutation: --force-send-all]";
      rcpt.status = "tamper_blocked";
      rcpt.logs.push(
        currentLang === "zh"
          ? "检测到批准后参数被改动！哈希封签失配，Euporia 已立即冻结执行。"
          : "Post-approval parameter mutation detected! Plan SHA-256 mismatch froze execution immediately."
      );
      renderScenarioDetail();
    });
  }

  /* ---------- Section 2: Live Router ---------- */
  function renderSampleChips() {
    const wrap = document.getElementById("sample-chips");
    const list = SAMPLE_PROMPTS[currentLang];
    wrap.innerHTML = list
      .map(
        (q, idx) =>
          `<button type="button" class="sample-chip" id="sample-chip-${idx}" data-q="${escapeHtml(q)}">${escapeHtml(q)}</button>`
      )
      .join("");
    wrap.querySelectorAll(".sample-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = document.getElementById("router-query-input");
        input.value = btn.getAttribute("data-q");
        updateRouterOutput();
      });
    });
  }

  function updateRouterOutput() {
    const q = document.getElementById("router-query-input").value;
    const res = routeInBrowser(q);
    const verdict = document.getElementById("router-verdict");
    const tbody = document.getElementById("router-results-body");

    if (res.action === "abstain") {
      verdict.innerHTML =
        currentLang === "zh"
          ? `<span class="status-word ochre">保持沉默 / 自动拒识 (ABSTAIN)</span>
             <p style="margin: 0.45rem 0 0; font-size: 0.9rem; color: var(--ink-secondary);">
               没有任何技能超过置信门槛。Euporia 选择不强行塞入无关的 SKILL.md，从而避免污染主模型的推理上下文（节省 ${res.savedPct}% 技能窗口开销）。
             </p>`
          : `<span class="status-word ochre">ABSTAIN (NO FALSE-POSITIVE INJECTION)</span>
             <p style="margin: 0.45rem 0 0; font-size: 0.9rem; color: var(--ink-secondary);">
               No skill exceeded the confidence gate (or single-verb polysemy was attenuated). Euporia keeps unrelated playbooks out of your prompt window (${res.savedPct}% tokens saved).
             </p>`;
    } else if (res.action === "compose") {
      const names = res.selected.map((s) => s.name).join(" + ");
      verdict.innerHTML =
        currentLang === "zh"
          ? `<span class="status-word terracotta">双技能协同挂载 (COMPOSE: ${escapeHtml(names)})</span>
             <p style="margin: 0.45rem 0 0; font-size: 0.9rem; color: var(--ink-secondary);">
               该请求横跨两个互补能力域（首位边际差 ${res.margin.toFixed(2)}），系统同时装入两份精简 L1 手册，仍比全量加载省下 ${res.savedPct}% 上下文。
             </p>`
          : `<span class="status-word terracotta">MULTI-SKILL COMPOSITION (${escapeHtml(names)})</span>
             <p style="margin: 0.45rem 0 0; font-size: 0.9rem; color: var(--ink-secondary);">
               Request spans two complementary skills (margin ${res.margin.toFixed(2)}); Euporia loads both L1 playbooks while deferring L2 references (${res.savedPct}% tokens saved).
             </p>`;
    } else {
      const winner = res.selected[0];
      verdict.innerHTML =
        currentLang === "zh"
          ? `<span class="status-word moss">精准分流 (ROUTE -> ${escapeHtml(winner.name)}) · 边际区分度 ${res.margin.toFixed(2)}</span>
             <p style="margin: 0.45rem 0 0; font-size: 0.9rem; color: var(--ink-secondary);">
               仅激活 <code>${escapeHtml(winner.name)}</code> 的 L1 操作手册（${winner.l1_tokens} tokens），其余 8 个技能与全部 L2 参考资料保持静默，节省 ${res.savedPct}% 上下文体积。
             </p>`
          : `<span class="status-word moss">CLEAR ROUTE -> ${escapeHtml(winner.name)} (Margin ${res.margin.toFixed(2)})</span>
             <p style="margin: 0.45rem 0 0; font-size: 0.9rem; color: var(--ink-secondary);">
               Activates only <code>${escapeHtml(winner.name)}</code> L1 playbook (${winner.l1_tokens} tokens) while keeping 8 sibling skills and L2 references unloaded (${res.savedPct}% tokens saved).
             </p>`;
    }

    if (!res.candidates.length) {
      tbody.innerHTML = `<tr><td colspan="5" style="color: var(--ink-muted);">${
        currentLang === "zh" ? "无重合特征词元。" : "No overlapping domain terms."
      }</td></tr>`;
      return;
    }

    const topScore = Math.max(res.candidates[0].score, 1);
    tbody.innerHTML = res.candidates
      .map((c) => {
        const pctWidth = Math.min(100, Math.round((c.score / topScore) * 100));
        const penaltyNote =
          c.neg > 0
            ? ` <span style="color: var(--accent-crimson); font-family: var(--font-mono); font-size: 0.76rem;">(-${c.neg.toFixed(1)} boundary gate)</span>`
            : "";
        return `
          <tr>
            <td><strong style="font-family: var(--font-mono);">${escapeHtml(c.skill.name)}</strong></td>
            <td style="font-family: var(--font-mono); font-size: 0.8rem; color: var(--ink-muted);">${escapeHtml(c.skill.collection)}</td>
            <td>
              <span style="font-family: var(--font-mono);">${c.score.toFixed(2)} (${(c.share * 100).toFixed(1)}%)</span>
              <div class="score-bar-wrap"><div class="score-bar-fill" style="width: ${pctWidth}%"></div></div>
            </td>
            <td>${escapeHtml(c.matched.join(", ") || "—")}${penaltyNote}</td>
            <td style="font-family: var(--font-mono); font-size: 0.8rem;">${c.skill.l1_tokens} tok / ${c.skill.l2_tokens} tok</td>
          </tr>
        `;
      })
      .join("");
  }

  /* ---------- Section 3: Skill Shelf & Link Command Builder ---------- */
  function renderShelf() {
    const skills = DATA.skills || [];
    const domains = ["all", ...Array.from(new Set(skills.map((s) => s.collection)))];
    const filterWrap = document.getElementById("domain-filters");
    filterWrap.innerHTML = domains
      .map(
        (d) =>
          `<button type="button" class="filter-btn ${d === activeDomain ? "active" : ""}" id="filter-${d}" data-domain="${d}">${
            d === "all" ? (currentLang === "zh" ? "全部域 (9)" : "All Domains (9)") : escapeHtml(d)
          }</button>`
      )
      .join("");

    filterWrap.querySelectorAll(".filter-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDomain = btn.getAttribute("data-domain");
        renderShelf();
      });
    });

    const filtered = skills.filter((s) => activeDomain === "all" || s.collection === activeDomain);
    const grid = document.getElementById("skill-shelf-grid");
    grid.innerHTML = filtered
      .map((s) => {
        const isSel = s.name === selectedSkillName;
        return `
          <article class="skill-entry ${isSel ? "selected" : ""}" id="skill-card-${escapeHtml(s.name)}" data-skill="${escapeHtml(s.name)}" tabindex="0">
            <div>
              <div class="skill-entry-meta">
                <span>${escapeHtml(s.collection)}</span>
                <span>${escapeHtml(s.license || "Apache-2.0")}</span>
              </div>
              <h3>${escapeHtml(s.name)}</h3>
              <p>${escapeHtml(s.description)}</p>
            </div>
            <div class="skill-entry-foot">
              <span>L1: ${s.l1_tokens} tok (${s.line_count}L)</span>
              <span>${escapeHtml(s.execution_mode)}</span>
            </div>
          </article>
        `;
      })
      .join("");

    grid.querySelectorAll(".skill-entry").forEach((card) => {
      const selectCard = () => {
        selectedSkillName = card.getAttribute("data-skill");
        document.getElementById("select-scope").value = "selected";
        renderShelf();
        updateLinkCommand();
      };
      card.addEventListener("click", selectCard);
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          selectCard();
        }
      });
    });

    updateLinkCommand();
  }

  function updateLinkCommand() {
    const agent = document.getElementById("select-agent").value;
    const osMode = document.getElementById("select-os").value;
    const scope = document.getElementById("select-scope").value;
    const skillObj =
      (DATA.skills || []).find((s) => s.name === selectedSkillName) ||
      (DATA.skills || [])[0] || { name: "project-hardness", path: "skills/engineering/project-hardness/SKILL.md" };

    const skillDir = skillObj.path.replace(/\/SKILL\.md$/, "");
    const optSel = document.getElementById("opt-scope-selected");
    optSel.textContent =
      currentLang === "zh" ? `当前选中：${skillObj.name}` : `Selected: ${skillObj.name}`;

    const agentPathsPosix = {
      claude: "~/.claude/skills",
      codex: "~/.codex/skills",
      cursor: "~/.cursor/skills",
      opencode: "~/.config/opencode/skills",
      gemini: "~/.gemini/skills",
    };
    const agentPathsWin = {
      claude: "$HOME\\.claude\\skills",
      codex: "$HOME\\.codex\\skills",
      cursor: "$HOME\\.cursor\\skills",
      opencode: "$HOME\\.config\\opencode\\skills",
      gemini: "$HOME\\.gemini\\skills",
    };

    let cmd = "";
    if (osMode === "cli") {
      cmd =
        scope === "all"
          ? `PYTHONPATH=src python3 -m euporia link --agent ${agent}`
          : `PYTHONPATH=src python3 -m euporia link --agent ${agent} --skill ${skillObj.name}`;
    } else if (osMode === "posix") {
      cmd =
        scope === "all"
          ? `PYTHONPATH=src python3 -m euporia link --agent ${agent}   # links all 9 verified skills`
          : `ln -s "$PWD/${skillDir}" ${agentPathsPosix[agent]}/${skillObj.name}`;
    } else {
      const winTarget = skillDir.replace(/\//g, "\\");
      cmd =
        scope === "all"
          ? `$env:PYTHONPATH="src"; python -m euporia link --agent ${agent}`
          : `New-Item -ItemType Junction -Path "${agentPathsWin[agent]}\\${skillObj.name}" -Target "$PWD\\${winTarget}"`;
    }

    document.getElementById("generated-link-cmd").textContent = cmd;
  }

  function renderUpstreamTable() {
    const tbody = document.getElementById("upstream-table-body");
    tbody.innerHTML = (DATA.upstream_packs || [])
      .map(
        (p) => `
        <tr>
          <td><strong style="font-family: var(--font-mono);">${escapeHtml(p.name)}</strong></td>
          <td><a href="https://github.com/${escapeHtml(p.repo)}" target="_blank" rel="noopener noreferrer">${escapeHtml(p.repo)}</a></td>
          <td style="font-family: var(--font-mono); font-size: 0.8rem;">${escapeHtml(p.commit.slice(0, 7))}</td>
          <td style="font-family: var(--font-mono); font-size: 0.8rem;">${escapeHtml(p.license)}</td>
          <td style="font-family: var(--font-mono); font-size: 0.78rem;">${escapeHtml(p.isolation_tier)}</td>
        </tr>
      `
      )
      .join("");
  }

  /* ---------- Event Wiring ---------- */
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentLang = btn.getAttribute("data-lang");
      SCENARIOS.forEach((_, idx) => resetReceipt(idx));
      applyStaticTranslations();
      renderScenarioTabs();
      renderScenarioDetail();
      renderSampleChips();
      updateRouterOutput();
      renderShelf();
    });
  });

  document.getElementById("router-form").addEventListener("submit", (e) => {
    e.preventDefault();
    updateRouterOutput();
  });

  document.getElementById("router-query-input").addEventListener("input", () => {
    updateRouterOutput();
  });

  ["select-agent", "select-os", "select-scope"].forEach((id) => {
    document.getElementById(id).addEventListener("change", updateLinkCommand);
  });

  document.getElementById("copy-cmd-btn").addEventListener("click", async () => {
    const text = document.getElementById("generated-link-cmd").textContent;
    const btn = document.getElementById("copy-cmd-btn");
    try {
      await navigator.clipboard.writeText(text);
      btn.textContent = I18N[currentLang].copiedBtn;
      setTimeout(() => {
        btn.textContent = I18N[currentLang].copyBtn;
      }, 1400);
    } catch (_) {
      btn.textContent = I18N[currentLang].copyBtn;
    }
  });

  /* Initial Render */
  applyStaticTranslations();
  renderScenarioTabs();
  renderScenarioDetail();
  renderSampleChips();
  updateRouterOutput();
  renderShelf();
  renderUpstreamTable();
})();
