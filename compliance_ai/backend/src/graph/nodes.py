"""
Workflow nodes for video compliance auditing.

Each node is a stateless function that processes input from the workflow
state and returns updates. Nodes are composed into a DAG by the workflow module.
"""

import json
import os
import re
from typing import Dict, Any, List

from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch
from langchain_core.messages import SystemMessage, HumanMessage

from backend.src.models.schemas import ComplianceIssue
from backend.src.services.video_indexer import VideoIndexerService


def ingest_video(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Video ingestion node: downloads, uploads to Azure VI, and extracts content.

    This node handles the complete video processing pipeline:
    1. Download YouTube video using yt-dlp
    2. Upload to Azure Video Indexer
    3. Wait for async processing
    4. Extract transcript and OCR text

    Args:
        state: Current workflow state containing video_url

    Returns:
        State updates with transcript, ocr_text, and metadata
    """
    video_url = state.get("video_url", "")
    video_id = state.get("video_id", "unknown")

    try:
        indexer = VideoIndexerService()

        # Download and upload
        local_path = indexer.download_youtube_video(video_url)
        azure_id = indexer.upload_video(local_path, video_name=video_id)

        # Cleanup local file
        if os.path.exists(local_path):
            os.remove(local_path)

        # Wait for Azure processing and extract results
        insights = indexer.wait_for_processing(azure_id)
        data = indexer.extract_data(insights)

        return {
            "transcript": data.get("transcript"),
            "ocr_text": data.get("ocr_text", []),
            "video_metadata": data.get("video_metadata", {}),
        }

    except Exception as e:
        return {
            "errors": [f"Ingestion failed: {str(e)}"],
            "final_status": "FAIL",
            "transcript": "",
            "ocr_text": [],
        }


def analyze_compliance(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compliance analysis node: performs RAG-based audit using Azure OpenAI.

    This node:
    1. Retrieves relevant compliance rules from vector store
    2. Constructs prompt with rules and video transcript
    3. Invokes LLM for analysis
    4. Parses and validates JSON response

    Args:
        state: Workflow state with transcript and ocr_text

    Returns:
        State updates with compliance_results, final_status, final_report
    """
    transcript = state.get("transcript", "")

    # Skip if no transcript available
    if not transcript:
        return {
            "final_status": "FAIL",
            "final_report": "Audit skipped: no transcript available",
        }

    # Initialize Azure services
    llm = AzureChatOpenAI(
        azure_deployment=os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT"),
        openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
        temperature=0.0,
    )

    embeddings = AzureOpenAIEmbeddings(
        azure_deployment="text-embedding-3-small",
        openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    )

    vector_store = AzureSearch(
        azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
        azure_search_key=os.getenv("AZURE_SEARCH_API_KEY"),
        index_name=os.getenv("AZURE_SEARCH_INDEX_NAME"),
        embedding_function=embeddings.embed_query,
    )

    # RAG retrieval
    ocr_context = " ".join(state.get("ocr_text", []))
    query = f"{transcript} {ocr_context}"
    docs = vector_store.similarity_search(query, k=3)
    rules = "\n\n".join([doc.page_content for doc in docs])

    # Build prompt
    system_prompt = _build_system_prompt(rules)
    user_message = _build_user_message(transcript, state.get("ocr_text", []), state.get("video_metadata", {}))

    try:
        response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_message)])
        parsed = _parse_llm_response(response.content)

        return {
            "compliance_results": parsed.get("compliance_results", []),
            "final_status": parsed.get("status", "FAIL"),
            "final_report": parsed.get("final_report", "Analysis complete"),
        }

    except Exception as e:
        return {
            "errors": [f"Analysis error: {str(e)}"],
            "final_status": "FAIL",
        }


def _build_system_prompt(rules: str) -> str:
    """Construct the system prompt with compliance rules."""
    return f"""
You are an AI compliance auditor for video content.

APPLICABLE REGULATIONS:
{rules}

TASK:
Analyze the provided video transcript and on-screen text for violations.
Return results as valid JSON matching this schema:

{{
    "compliance_results": [
        {{
            "category": "Violation type",
            "severity": "CRITICAL" or "WARNING",
            "description": "Specific violation details"
        }}
    ],
    "status": "PASS" or "FAIL",
    "final_report": "Executive summary of findings"
}}

If no violations exist, return empty compliance_results and status "PASS".
"""


def _build_user_message(transcript: str, ocr_text: List[str], metadata: Dict) -> str:
    """Construct the user message with video content."""
    ocr_section = f"\nON-SCREEN TEXT:\n{' '.join(ocr_text)}" if ocr_text else ""

    return f"""
VIDEO CONTENT FOR ANALYSIS:

Metadata: {json.dumps(metadata, default=str)}

TRANSCRIPT:
{transcript}
{ocr_section}
"""


def _parse_llm_response(content: str) -> Dict[str, Any]:
    """
    Parse LLM response, handling markdown code blocks.

    Args:
        content: Raw response from LLM

    Returns:
        Parsed JSON as dictionary
    """
    # Extract JSON from markdown code blocks if present
    if "```" in content:
        match = re.search(r"```(?:json)?\s*(.*?)```", content, re.DOTALL)
        if match:
            content = match.group(1)

    return json.loads(content.strip())
