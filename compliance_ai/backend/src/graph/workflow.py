"""
LangGraph workflow orchestration for video compliance auditing.

This module defines the DAG (Directed Acyclic Graph) that orchestrates
the end-to-end compliance audit process:
    1. Video ingestion and transcription
    2. AI-powered compliance analysis using RAG
"""

from langgraph.graph import StateGraph, END

from backend.src.models.schemas import VideoAuditState
from backend.src.graph.nodes import ingest_video, analyze_compliance


def build_workflow() -> StateGraph:
    """
    Construct and compile the compliance audit workflow.

    Returns:
        Compiled StateGraph ready for execution
    """
    # Initialize graph with typed state
    graph = StateGraph(VideoAuditState)

    # Register processing nodes
    graph.add_node("ingestion", ingest_video)
    graph.add_node("analysis", analyze_compliance)

    # Define execution flow
    graph.set_entry_point("ingestion")
    graph.add_edge("ingestion", "analysis")
    graph.add_edge("analysis", END)

    return graph.compile()


# Compiled workflow instance
app = build_workflow()
