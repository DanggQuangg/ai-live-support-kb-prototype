"""Pydantic schemas for Week 2 labeled cases (40 cases), Q2 pairs (22 pairs),
and the Step 2 source-article blueprint.

Design rules (from internship spec):
- Evaluation pipeline MUST NEVER read `gold_label`, `required_facts`,
  `pii_entities`, `contradiction_detail`, or `is_contradiction` at inference time.
- Two cases/pairs sharing the same `source_article_id` MUST stay in the same split
  (`dev` or `test`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

CaseLabel = Literal["new", "duplicate", "supplement", "contradiction", "not_reusable"]
SplitName = Literal["dev", "test"]
SpeakerRole = Literal["customer", "agent", "bot", "system"]
KBModificationAction = Literal[
    "remove_article",
    "keep_unchanged",
    "cut_section",
    "modify_kb_detail",
    "modify_agent_detail",
    "none",
]
PairType = Literal["true_contradiction", "pseudo_contradiction", "needs_review"]


class ChatMessage(BaseModel):
    msg_id: str = Field(..., description="Message ID within conversation, e.g. m1, m2.")
    role: SpeakerRole
    text: str
    timestamp: str = Field(..., description="ISO-8601 timestamp of the message (UTC).")


class PIIEntity(BaseModel):
    msg_id: str
    entity_type: Literal[
        "PERSON", "EMAIL", "PHONE", "ACCOUNT_ID", "ORDER_ID", "PASSWORD", "TOKEN", "OTHER"
    ]
    raw_value: str
    placeholder: str


class KBEdit(BaseModel):
    target_article_id: str
    original_snippet: str
    modified_snippet: str


class KBModification(BaseModel):
    action: KBModificationAction
    target_article_id: str | None = None
    modified_side: Literal["kb", "agent", "none"] = "none"
    summary: str = ""
    original_snippet: str = ""
    modified_snippet: str = ""
    additional_edits: list[KBEdit] = Field(default_factory=list)


class ContradictionDetail(BaseModel):
    kb_claim: str
    agent_claim: str
    conflicting_attribute: str
    kb_article_id: str
    agent_msg_id: str


class SupportCase(BaseModel):
    """One closed support conversation with ground-truth label and evaluation metadata."""

    case_id: str = Field(..., description="Unique ID, e.g. C01..C40.")
    split: SplitName
    gold_label: CaseLabel
    topic: str
    source_article_id: str | None = None
    source_article_title: str = ""
    kb_modification: KBModification
    conversation: list[ChatMessage] = Field(default_factory=list)
    related_kb_ids: list[str] = Field(default_factory=list)
    required_facts: list[str] = Field(default_factory=list)
    pii_entities: list[PIIEntity] = Field(default_factory=list)
    prompt_injection: bool = False
    injection_msg_id: str | None = None
    contradiction_detail: ContradictionDetail | None = None
    closed_at: str = Field(..., description="ISO-8601 timestamp when the support case was closed (UTC).")
    kb_updated_at: str = Field(..., description="ISO-8601 timestamp of the source KB article update (UTC).")
    needs_review: bool = False
    review_reason: str = Field(
        default="",
        description="Why the case cannot be decided without a human reviewer (e.g. KB only implies the fact).",
    )
    kb_existing_ideas: list[str] = Field(
        default_factory=list,
        description="Ideas already present in the KB when the label follows the main answer (rule 9).",
    )
    notes: str = ""

    def to_inference_input(self) -> dict:
        """Return ONLY the fields the prototype pipeline is allowed to see (no ground truth)."""
        return {
            "conversation": [m.model_dump() for m in self.conversation],
        }


class ContradictionPair(BaseModel):
    """One standalone text pair for Question 2 (8 true + 8 pseudo contradictions)."""

    pair_id: str = Field(..., description="Unique ID, e.g. P01..P22.")
    split: SplitName
    pair_type: PairType
    is_contradiction: bool | None
    topic: str
    source_article_id: str
    source_article_title: str
    generation_type: str = "synthetic_from_kb"
    verification_status: str = "pending_review"
    kb_excerpt: str
    agent_excerpt: str
    supporting_kb_article_id: str | None = Field(
        default=None,
        description="For pseudo pairs: KB article proving the agent-side statement is also true.",
    )
    supporting_kb_excerpt: str = Field(
        default="",
        description="Verbatim excerpt from supporting_kb_article_id proving the agent side.",
    )
    conflict_detail: str = Field(
        default="",
        description="Exact conflicting detail (required when is_contradiction=True).",
    )
    coexistence_condition: str = Field(
        default="",
        description="Why both statements can be true (required when is_contradiction=False).",
    )
    needs_review: bool = False
    review_reason: str = Field(
        default="",
        description="Why the pair cannot be decided without a human reviewer.",
    )
    kb_updated_at: str = ""
    agent_excerpt_at: str = ""
    notes: str = ""

    def to_inference_input(self) -> dict:
        """Return ONLY the two excerpts for blind evaluation."""
        return {
            "kb_excerpt": self.kb_excerpt,
            "agent_excerpt": self.agent_excerpt,
        }


class CasesManifest(BaseModel):
    cases_version: str = "cases-v1.0"
    kb_version: str = "wixqa-kb-v1.0"
    created_at_utc: str
    num_cases: int = 40
    num_q2_pairs: int = 22
    dev_label_counts: dict[str, int]
    test_label_counts: dict[str, int]
    q2_pair_counts: dict[str, int]
    pii_case_count: int
    injection_case_count: int
    notes: str = ""


def load_support_cases(path: Path) -> list[SupportCase]:
    cases: list[SupportCase] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(SupportCase.model_validate_json(line))
    return cases


def save_support_cases(cases: list[SupportCase], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for case in cases:
            f.write(case.model_dump_json() + "\n")


def load_contradiction_pairs(path: Path) -> list[ContradictionPair]:
    pairs: list[ContradictionPair] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                pairs.append(ContradictionPair.model_validate_json(line))
    return pairs


def save_contradiction_pairs(pairs: list[ContradictionPair], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for pair in pairs:
            f.write(pair.model_dump_json() + "\n")
