import operator
from typing import Annotated, TypedDict


class ResearchState(TypedDict, total=False):
    # User input
    question: str
    thread_id: str

    # Research planning
    sub_questions: list[str]
    research_scope: str
    selected_sources: list[str]
    search_iterations: int

    # Parallel subgraph outputs (accumulated via operator.add)
    web_search_results: list[dict]
    academic_search_results: list[dict]
    raw_documents: Annotated[list[dict], operator.add]

    # Merged & deduplicated documents
    documents: list[dict]

    # Evidence pipeline
    evidence: Annotated[list[dict], operator.add]
    verified_claims: Annotated[list[dict], operator.add]
    missing_information: list[str]
    is_sufficient: bool
    has_limitations_warning: bool

    # Report generation & self-improvement
    draft_report: str
    quality_feedback: dict
    initial_quality_score: int
    improved_quality_score: int
    final_report: str

    # Human review
    approval_status: str
    human_feedback: str

    # Workflow tracking
    research_status: str
    errors: Annotated[list[str], operator.add]