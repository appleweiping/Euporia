"""Contrastive 5-Field BM25F Margin Router with Negative-Boundary Repulsion.

Replaces flat substring/bag-of-words skill lookup with:
  1. Field-weighted BM25F (`name`, `triggers`, `description`, `headings`, `collection`)
  2. Bilingual English + CJK character/bigram tokenization and intent synonym expansion
  3. Contrastive negative-trigger repulsion (`-gamma * Psi_neg(q, s)`) and opt-in persona gating
  4. Top-1 vs Top-2 discriminative margin `Delta(q)` for `route`, `compose`, or `abstain`
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Sequence

from .parser import SkillIR

TOKEN_RE = re.compile(r"[a-z0-9]+|[\u3400-\u9fff]+", re.IGNORECASE)
CJK_RE = re.compile(r"[\u3400-\u9fff]")

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "by",
    "can",
    "do",
    "for",
    "from",
    "help",
    "how",
    "i",
    "in",
    "into",
    "is",
    "it",
    "me",
    "my",
    "need",
    "of",
    "on",
    "or",
    "please",
    "some",
    "that",
    "the",
    "this",
    "to",
    "use",
    "want",
    "when",
    "with",
    "without",
    "帮我",
    "一下",
    "怎么",
    "如何",
    "可以",
    "一个",
    "这个",
    "那个",
    "的",
    "了",
    "和",
    "在",
    "把",
}

BILINGUAL_SYNONYMS: dict[str, set[str]] = {
    "调试": {"debug", "debugging", "diagnose"},
    "排查": {"debug", "debugging", "diagnose", "troubleshooting"},
    "故障": {"failure", "troubleshooting"},
    "根因": {"root", "cause"},
    "根本原因": {"root", "cause"},
    "测试": {"test", "testing", "tests"},
    "失败": {"failure", "failing", "failed", "broken"},
    "报错": {"error", "debug"},
    "异常": {"unexpected", "error"},
    "整理": {"organize", "tidy", "clean", "inventory", "maintenance"},
    "磁盘": {"drive", "drives", "workstation", "disk"},
    "硬盘": {"drive", "drives", "workstation"},
    "下载": {"downloads", "folder", "move"},
    "回滚": {"rollback", "undo", "manifest"},
    "飞书": {"feishu", "lark", "bitable", "wiki", "docs"},
    "多维表格": {"feishu", "lark", "bitable", "base"},
    "知识库": {"feishu", "lark", "wiki"},
    "视频号": {"channels", "video", "tencent", "upload", "publish"},
    "上传视频": {"upload", "video", "publish", "channels"},
    "定时发布": {"schedule", "publish", "upload"},
    "未读": {"unread", "triage", "summarize", "messages", "chat"},
    "草稿": {"draft", "outbox", "prefill", "reply"},
    "聊天": {"chat", "messages", "wechat", "whatsapp", "qq"},
    "回复": {"reply", "replies", "draft", "outbox"},
    "小说": {"novel", "prose", "literature", "book", "manga"},
    "传记": {"biography", "literature", "manga"},
    "漫画": {"manga", "comic", "storyboard", "panel", "script"},
    "分镜": {"storyboard", "panel", "manga", "script"},
    "爆炸半径": {"blast", "radius", "impact", "dependents", "hardness"},
    "波及面": {"blast", "radius", "impact", "dependents", "hardness"},
    "陌生": {"unfamiliar", "architecture", "scan", "hardness"},
    "架构": {"architecture", "topology", "modules", "hardness"},
    "锁文件": {"lockfile", "lock", "pin", "merkle", "steward"},
    "供应链": {"supply", "chain", "audit", "trust", "security", "steward"},
    "审计": {"audit", "security", "verify", "trust", "steward"},
    "冲突": {"collision", "collisions", "overlap", "margin", "steward"},
    "挂载": {"link", "symlink", "junction", "install", "steward"},
    "立党": {"lidang", "perspective"},
    "辅助模型": {"sidecar", "deepseek", "mcp"},
}

FIELD_WEIGHTS = {
    "name": 4.0,
    "triggers": 3.4,
    "description": 2.1,
    "headings": 1.0,
    "collection": 0.9,
}
FIELD_B = {
    "name": 0.25,
    "triggers": 0.35,
    "description": 0.65,
    "headings": 0.50,
    "collection": 0.20,
}
BM25_K1 = 1.2
ABSTAIN_THRESHOLD = 2.15
COMPOSE_MARGIN_MAX = 0.20


@dataclass(frozen=True)
class RouteCandidate:
    skill: SkillIR
    score: float
    probability: float
    positive_score: float
    negative_penalty: float
    matched_terms: tuple[str, ...]
    l0_tokens: int
    l1_tokens: int
    l2_tokens: int

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["skill"] = self.skill.to_dict()
        data["matched_terms"] = list(self.matched_terms)
        return data


@dataclass(frozen=True)
class RouteDecision:
    query: str
    action: str  # "route" | "compose" | "abstain"
    margin: float
    selected: tuple[str, ...]
    rationale: str
    context_budget: dict[str, int | float]
    candidates: tuple[RouteCandidate, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "action": self.action,
            "margin": round(self.margin, 4),
            "selected": list(self.selected),
            "rationale": self.rationale,
            "context_budget": self.context_budget,
            "candidates": [c.to_dict() for c in self.candidates],
        }


def _stem_token(token: str) -> str:
    if len(token) > 5 and token.endswith("ing"):
        return token[:-3]
    if len(token) > 4 and token.endswith("ed"):
        return token[:-2]
    if len(token) > 4 and token.endswith("es"):
        return token[:-2]
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def tokenize_list(text: str, *, drop_stopwords: bool = True) -> list[str]:
    normalized = text.casefold().replace("_", "-")
    tokens: list[str] = []
    for raw in TOKEN_RE.findall(normalized):
        if CJK_RE.search(raw):
            chars = [c for c in raw if CJK_RE.fullmatch(c)]
            if len(chars) == 1:
                if not drop_stopwords or chars[0] not in STOPWORDS:
                    tokens.append(chars[0])
            else:
                for idx in range(len(chars) - 1):
                    bg = "".join(chars[idx : idx + 2])
                    if not drop_stopwords or bg not in STOPWORDS:
                        tokens.append(bg)
        else:
            if drop_stopwords and (raw in STOPWORDS or (len(raw) == 1 and not raw.isdigit())):
                continue
            tokens.append(raw)
            stemmed = _stem_token(raw)
            if (
                stemmed != raw
                and len(stemmed) >= 2
                and (not drop_stopwords or stemmed not in STOPWORDS)
            ):
                tokens.append(stemmed)
    return tokens


def expand_query_terms(query: str) -> tuple[list[str], set[str]]:
    base = tokenize_list(query, drop_stopwords=True)
    expanded: set[str] = set()
    lower = query.casefold()
    for phrase, aliases in BILINGUAL_SYNONYMS.items():
        if phrase in lower:
            for alias in aliases:
                expanded.add(alias)
                expanded.add(_stem_token(alias))
    return base, expanded


def _field_counters(skill: SkillIR) -> dict[str, Counter[str]]:
    return {
        "name": Counter(tokenize_list(skill.name, drop_stopwords=False)),
        "triggers": Counter(tokenize_list(" ".join(skill.triggers), drop_stopwords=True)),
        "description": Counter(tokenize_list(skill.description, drop_stopwords=True)),
        "headings": Counter(tokenize_list(" ".join(skill.headings), drop_stopwords=True)),
        "collection": Counter(tokenize_list(skill.collection, drop_stopwords=False)),
    }


def route_query(
    skills: Sequence[SkillIR],
    query: str,
    *,
    limit: int = 10,
    collection: str = "",
) -> RouteDecision:
    query_clean = " ".join(query.split())
    usable = [
        s
        for s in skills
        if not s.parse_error and s.name and (not collection or s.collection == collection)
    ]
    total_l0 = sum(s.l0_tokens for s in usable)
    total_eager = sum(s.l1_tokens + s.l2_tokens for s in usable)

    if not query_clean or not usable:
        return RouteDecision(
            query=query,
            action="abstain",
            margin=0.0,
            selected=(),
            rationale="Empty query or no valid skills discovered.",
            context_budget={
                "catalog_l0_tokens": total_l0,
                "activated_l1_tokens": 0,
                "deferred_l2_tokens": sum(s.l2_tokens for s in usable),
                "eager_all_tokens": total_eager,
                "tokens_saved_pct": 100.0 if total_eager else 0.0,
            },
            candidates=(),
        )

    base_terms, synonym_terms = expand_query_terms(query_clean)
    all_query_terms: dict[str, float] = {}
    for term in base_terms:
        all_query_terms[term] = max(all_query_terms.get(term, 0.0), 1.0)
    for term in synonym_terms:
        all_query_terms[term] = max(all_query_terms.get(term, 0.0), 0.72)

    docs_fields = [_field_counters(s) for s in usable]
    n_docs = len(usable)

    df: Counter[str] = Counter()
    field_avg_len: dict[str, float] = {}
    for fname in FIELD_WEIGHTS:
        lengths = [sum(doc[fname].values()) for doc in docs_fields]
        field_avg_len[fname] = max(1.0, sum(lengths) / max(1, n_docs))
    for doc in docs_fields:
        doc_vocab = set().union(*(c.keys() for c in doc.values()))
        for tok in doc_vocab:
            df[tok] += 1

    def idf(term: str) -> float:
        doc_freq = df.get(term, 0)
        return math.log(1.0 + (n_docs - doc_freq + 0.5) / (doc_freq + 0.5))

    q_lower = query_clean.casefold()
    raw_candidates: list[tuple[SkillIR, float, float, float, list[str]]] = []

    for skill, fields in zip(usable, docs_fields):
        pos_score = 0.0
        matched: set[str] = set()

        for term, q_weight in all_query_terms.items():
            term_tf_weighted = 0.0
            for fname, fweight in FIELD_WEIGHTS.items():
                tf = fields[fname].get(term, 0)
                if not tf:
                    continue
                flen = sum(fields[fname].values())
                b = FIELD_B[fname]
                norm_tf = tf / (1.0 - b + b * (flen / field_avg_len[fname]))
                term_tf_weighted += fweight * norm_tf
            if term_tf_weighted > 0:
                matched.add(term)
                bm25f = (term_tf_weighted * (BM25_K1 + 1.0)) / (BM25_K1 + term_tf_weighted)
                pos_score += q_weight * idf(term) * bm25f

        # Contiguous phrase / name bonus
        skill_name_norm = skill.name.casefold()
        explicit_name_hit = (
            skill_name_norm in q_lower or skill_name_norm.replace("-", " ") in q_lower
        )
        if explicit_name_hit:
            pos_score += 8.5
            matched.add(skill_name_norm)

        for trig in skill.triggers:
            trig_norm = trig.casefold()
            if len(trig_norm) >= 5 and trig_norm in q_lower:
                pos_score += 4.0

        # Corroboration factor kappa(q, s): suppress single-word polysemy traps on long queries
        unique_base_roots = {_stem_token(t) for t in base_terms if len(t) >= 2}
        matched_roots = {_stem_token(t) for t in matched}
        if not explicit_name_hit and len(unique_base_roots) >= 4 and len(matched_roots) <= 1:
            pos_score *= 0.42

        # Negative-trigger contrastive repulsion
        neg_penalty = 0.0
        if skill.negative_triggers and skill_name_norm not in q_lower:
            neg_tokens = set(tokenize_list(" ".join(skill.negative_triggers), drop_stopwords=True))
            neg_hits = neg_tokens & (set(base_terms) | synonym_terms)
            if len(neg_hits) >= 2:
                neg_penalty += 1.35 * sum(idf(t) for t in neg_hits)

        # Opt-in persona skills only fire when explicitly named or addressed
        if skill.execution_mode == "opt-in-persona" or not skill.implicit_invocation:
            persona_markers = {"lidang", "立党"}
            if not any(m in q_lower for m in persona_markers):
                neg_penalty += 12.0

        net_score = max(0.0, pos_score - neg_penalty)
        if net_score > 0:
            raw_candidates.append(
                (skill, net_score, pos_score, neg_penalty, sorted(matched)[:10])
            )

    raw_candidates.sort(key=lambda item: (-item[1], item[0].name.casefold(), item[0].path))
    visible = raw_candidates[: max(0, limit)]

    if visible:
        max_s = visible[0][1]
        exps = [math.exp((item[1] - max_s) / 2.2) for item in visible]
        denom = sum(exps) or 1.0
    else:
        exps = []
        denom = 1.0

    candidates = tuple(
        RouteCandidate(
            skill=item[0],
            score=round(item[1], 3),
            probability=round(exp_val / denom, 4),
            positive_score=round(item[2], 3),
            negative_penalty=round(item[3], 3),
            matched_terms=tuple(item[4]),
            l0_tokens=item[0].l0_tokens,
            l1_tokens=item[0].l1_tokens,
            l2_tokens=item[0].l2_tokens,
        )
        for item, exp_val in zip(visible, exps)
    )

    if not candidates or candidates[0].score < ABSTAIN_THRESHOLD:
        return RouteDecision(
            query=query_clean,
            action="abstain",
            margin=0.0,
            selected=(),
            rationale=(
                "Top candidate score fell below the confidence threshold; "
                "Euporia abstains rather than injecting an unrelated skill into context."
            ),
            context_budget={
                "catalog_l0_tokens": total_l0,
                "activated_l1_tokens": 0,
                "deferred_l2_tokens": sum(s.l2_tokens for s in usable),
                "eager_all_tokens": total_eager,
                "tokens_saved_pct": round(
                    100.0 * (1.0 - total_l0 / max(1, total_eager)), 1
                ),
            },
            candidates=candidates,
        )

    top1 = candidates[0]
    top2_score = candidates[1].score if len(candidates) > 1 else 0.0
    margin = (top1.score - top2_score) / max(top1.score, 1e-6)

    if (
        len(candidates) > 1
        and margin < COMPOSE_MARGIN_MAX
        and candidates[1].score >= ABSTAIN_THRESHOLD
    ):
        top2 = candidates[1]
        selected = (top1.skill.name, top2.skill.name)
        activated_l1 = top1.l1_tokens + top2.l1_tokens
        action = "compose"
        rationale = (
            f"Request spans two complementary skills ('{top1.skill.name}' and '{top2.skill.name}', "
            f"margin {margin:.2f}); load both L1 playbooks while keeping L2 references deferred."
        )
    else:
        selected = (top1.skill.name,)
        activated_l1 = top1.l1_tokens
        action = "route"
        runner_note = (
            f" ahead of '{candidates[1].skill.name}' ({candidates[1].score:.2f})"
            if len(candidates) > 1
            else ""
        )
        rationale = (
            f"Selected '{top1.skill.name}' with score {top1.score:.2f}{runner_note} "
            f"and discriminative margin {margin:.2f}."
        )

    used_tokens = total_l0 + activated_l1
    saved_pct = round(100.0 * max(0.0, 1.0 - used_tokens / max(1, total_eager)), 1)

    return RouteDecision(
        query=query_clean,
        action=action,
        margin=round(margin, 4),
        selected=selected,
        rationale=rationale,
        context_budget={
            "catalog_l0_tokens": total_l0,
            "activated_l1_tokens": activated_l1,
            "active_total_tokens": used_tokens,
            "deferred_l2_tokens": sum(s.l2_tokens for s in usable),
            "eager_all_tokens": total_eager,
            "tokens_saved_pct": saved_pct,
        },
        candidates=candidates,
    )


def search_skills_compat(
    skills: Sequence[SkillIR], query: str, limit: int = 10, collection: str = ""
) -> list[tuple[int, SkillIR]]:
    """Integer-score compatibility adapter for `tools/skill_catalog.py search`."""
    decision = route_query(skills, query, limit=limit, collection=collection)
    return [(max(1, round(c.score * 10)), c.skill) for c in decision.candidates]
