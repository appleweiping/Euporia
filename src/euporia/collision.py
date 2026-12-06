"""Pairwise trigger-collision analyzer and progressive context compression profiler."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any, Sequence

from .parser import SkillIR
from .router import tokenize_list


@dataclass(frozen=True)
class CollisionPair:
    skill_a: str
    skill_b: str
    idf_jaccard: float
    cosine: float
    shared_terms: tuple[str, ...]
    status: str  # "clean" | "watch" | "collision"

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["shared_terms"] = list(self.shared_terms)
        return payload


def analyze_collisions(
    skills: Sequence[SkillIR],
    *,
    watch_threshold: float = 0.18,
    collision_threshold: float = 0.30,
) -> dict[str, Any]:
    usable = [s for s in skills if not s.parse_error and s.name]
    n_docs = len(usable)
    vectors: list[Counter[str]] = []
    df: Counter[str] = Counter()

    for s in usable:
        routing_text = " ".join([s.name, *s.triggers, s.description])
        counts = Counter(tokenize_list(routing_text, drop_stopwords=True))
        vectors.append(counts)
        for tok in counts:
            df[tok] += 1

    def idf(term: str) -> float:
        freq = df.get(term, 0)
        return math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5))

    tfidf_vecs: list[dict[str, float]] = []
    for counts in vectors:
        vec = {tok: (1.0 + math.log(tf)) * idf(tok) for tok, tf in counts.items()}
        tfidf_vecs.append(vec)

    pairs: list[CollisionPair] = []
    for i in range(n_docs):
        for j in range(i + 1, n_docs):
            va, vb = tfidf_vecs[i], tfidf_vecs[j]
            vocab = set(va) | set(vb)
            if not vocab:
                continue
            inter_keys = set(va) & set(vb)
            min_sum = sum(min(va.get(k, 0.0), vb.get(k, 0.0)) for k in inter_keys)
            max_sum = sum(max(va.get(k, 0.0), vb.get(k, 0.0)) for k in vocab)
            idf_jaccard = min_sum / max(max_sum, 1e-9)

            dot = sum(va[k] * vb[k] for k in inter_keys)
            norm_a = math.sqrt(sum(v * v for v in va.values()))
            norm_b = math.sqrt(sum(v * v for v in vb.values()))
            cosine = dot / max(norm_a * norm_b, 1e-9)

            top_shared = sorted(
                inter_keys, key=lambda k: -(min(va[k], vb[k]))
            )[:6]
            if idf_jaccard >= collision_threshold:
                status = "collision"
            elif idf_jaccard >= watch_threshold:
                status = "watch"
            else:
                status = "clean"

            pairs.append(
                CollisionPair(
                    skill_a=usable[i].name,
                    skill_b=usable[j].name,
                    idf_jaccard=round(idf_jaccard, 4),
                    cosine=round(cosine, 4),
                    shared_terms=tuple(top_shared),
                    status=status,
                )
            )

    pairs.sort(key=lambda p: (-p.idf_jaccard, -p.cosine, p.skill_a, p.skill_b))

    total_l0 = sum(s.l0_tokens for s in usable)
    avg_l1 = round(sum(s.l1_tokens for s in usable) / max(1, n_docs))
    total_l1 = sum(s.l1_tokens for s in usable)
    total_l2 = sum(s.l2_tokens for s in usable)
    eager_total = total_l1 + total_l2
    typical_active = total_l0 + avg_l1

    return {
        "skill_count": n_docs,
        "max_idf_jaccard": pairs[0].idf_jaccard if pairs else 0.0,
        "collision_count": sum(p.status == "collision" for p in pairs),
        "watch_count": sum(p.status == "watch" for p in pairs),
        "progressive_context_profile": {
            "total_l0_index_tokens": total_l0,
            "mean_single_l1_playbook_tokens": avg_l1,
            "typical_routed_turn_tokens": typical_active,
            "total_l1_all_skills_tokens": total_l1,
            "total_l2_deferred_tokens": total_l2,
            "eager_unmanaged_tokens": eager_total,
            "compression_ratio": round(eager_total / max(1, typical_active), 2),
            "tokens_saved_pct": round(
                100.0 * max(0.0, 1.0 - typical_active / max(1, eager_total)), 1
            ),
        },
        "pairs": [p.to_dict() for p in pairs],
    }
