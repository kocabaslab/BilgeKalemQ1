from langgraph.graph import StateGraph, END
from schemas.state import AetherState
from nodes.style_dna import run_style_dna
from nodes.data_lens import run_data_lens
from nodes.chrono_scribe import run_chrono_scribe, inject_verified_citations
from nodes.cite_guard import run_cite_guard
from nodes.rigor_judge import run_rigor_judge
from nodes.refine_forge import run_refine_forge
from nodes.journal_compass import run_journal_compass
from services.template_renderer import render_final_templates


def should_continue_review(state: AetherState) -> str:
    if state.get("review_round", 0) <= 1:
        return "refine_forge"
    return "render_templates"


def build_aetherpress_graph():
    workflow = StateGraph(AetherState)
    workflow.add_node("style_dna", run_style_dna)
    workflow.add_node("data_lens", run_data_lens)
    workflow.add_node("chrono_scribe", run_chrono_scribe)
    workflow.add_node("cite_guard", run_cite_guard)
    workflow.add_node("sync_citations", inject_verified_citations)
    workflow.add_node("rigor_judge", run_rigor_judge)
    workflow.add_node("refine_forge", run_refine_forge)
    workflow.add_node("render_templates", render_final_templates)
    workflow.add_node("journal_compass", run_journal_compass)

    workflow.set_entry_point("style_dna")
    workflow.add_edge("style_dna", "data_lens")
    workflow.add_edge("data_lens", "chrono_scribe")
    workflow.add_edge("chrono_scribe", "cite_guard")
    workflow.add_edge("cite_guard", "sync_citations")
    workflow.add_edge("sync_citations", "rigor_judge")
    workflow.add_conditional_edges(
        "rigor_judge",
        should_continue_review,
        {"refine_forge": "refine_forge", "render_templates": "render_templates"},
    )
    workflow.add_edge("refine_forge", "rigor_judge")
    workflow.add_edge("render_templates", "journal_compass")
    workflow.add_edge("journal_compass", END)
    return workflow.compile()
