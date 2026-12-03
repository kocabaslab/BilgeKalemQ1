from __future__ import annotations
from typing import Annotated, Literal, Optional
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


def merge_dicts(left: dict, right: dict) -> dict:
    updated = dict(left)
    updated.update(right)
    return updated


class AuthorProfile(BaseModel):
    figure_ordering_logic: list[str] = Field(default_factory=list)
    figure_legend_style: str = ""
    methods_subsection_order: list[str] = Field(default_factory=list)
    statistical_reporting_style: list[str] = Field(default_factory=list)
    prose_style_notes: str = ""
    preferred_phrases: list[str] = Field(default_factory=list)


class FigureSpec(BaseModel):
    figure_number: int
    source_file: str
    title: str
    legend: str
    linked_data_summary: str = ""


class VerifiedCitation(BaseModel):
    cite_key: str
    title: str
    authors: list[str]
    year: int
    journal: str
    doi: str
    mla_formatted: str
    verified: bool = True


class ReviewCritique(BaseModel):
    round_number: int
    major_concerns: list[str] = Field(default_factory=list)
    minor_concerns: list[str] = Field(default_factory=list)
    missing_limitations: list[str] = Field(default_factory=list)
    decision: Literal["Major Revision", "Minor Revision", "Accept"]


class ManuscriptDraft(BaseModel):
    title: str = ""
    authors: str = ""
    affiliations: str = ""
    abstract: str = ""
    keywords: list[str] = Field(default_factory=list)
    introduction: str = ""
    materials_and_methods: str = ""
    results: str = ""
    discussion: str = ""
    limitations: str = ""
    conclusions: str = ""


class JournalRecommendation(BaseModel):
    journal_name: str
    match_score: str
    impact_factor: str
    citescore: str
    first_decision_days: str


class AetherState(TypedDict):
    config_path: str
    past_papers_dir: str
    raw_data_dir: str
    docx_template_path: str
    latex_template_dir: str
    author_profile: Optional[AuthorProfile]
    figures: list[FigureSpec]
    statistical_summaries: Annotated[dict, merge_dicts]
    manuscript: ManuscriptDraft
    citations: list[VerifiedCitation]
    unverified_claims: list[str]
    review_round: int
    critiques: list[ReviewCritique]
    journal_recommendations: list[JournalRecommendation]
    final_docx_path: str
    final_pdf_path: str
