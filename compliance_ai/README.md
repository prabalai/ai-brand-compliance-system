# AI Brand Compliance System

An automated video compliance auditing platform that leverages AI to detect regulatory violations in video content. Built with LangGraph for workflow orchestration, Azure OpenAI for reasoning, and RAG for grounding analysis in actual compliance rules.

## Features

- **Automated Video Analysis**: Extract speech-to-text and on-screen text from YouTube videos
- **RAG-Powered Compliance Checking**: Retrieve relevant regulations from a vector knowledge base
- **LangGraph Workflow**: Two-stage pipeline (Ingestion -> Analysis) with stateful orchestration
- **REST API**: FastAPI-based endpoints for integration with frontend applications
- **CLI Tool**: Run audits directly from the terminal
- **Azure Observability**: Full telemetry tracking with Azure Monitor

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     API Request (POST /audit)                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   LangGraph Workflow                         │
│  ┌──────────────┐          ┌──────────────┐                 │
│  │  Ingestion   │ ────────▶│   Analysis   │                 │
│  │    Node      │          │     Node     │                 │
│  └──────────────┘          └──────────────┘                 │
│         │                       │                            │
│         ▼                       ▼                            │
│  - YouTube download      - RAG retrieval                     │
│  - Azure VI upload       - LLM reasoning                     │
│  - Transcript/OCR        - Violation detection               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Azure Services                            │
│  Video Indexer │ AI Search │ Azure OpenAI │ Azure Monitor   │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- Azure subscription with:
  - Azure OpenAI (GPT-4 + embeddings deployed)
  - Azure AI Search (with semantic search)
  - Azure Video Indexer
  - Azure Monitor (Application Insights)

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd ai-brand-compliance-system/compliance_ai

# Install dependencies with uv
uv sync

# Configure environment variables
cp .env.example .env
# Edit .env with your Azure credentials
```

### Configuration

Create a `.env` file with the following:

```env
# Azure OpenAI
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_VERSION=2024-02-01
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small

# Azure AI Search
AZURE_SEARCH_ENDPOINT=https://your-search.search.windows.net
AZURE_SEARCH_API_KEY=your_key
AZURE_SEARCH_INDEX_NAME=compliance-rules

# Azure Video Indexer
AZURE_VI_NAME=your-video-indexer
AZURE_VI_LOCATION=your-location
AZURE_VI_ACCOUNT_ID=your-account-id
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_RESOURCE_GROUP=your-resource-group

# Azure Monitor (optional)
APPLICATIONINSIGHTS_CONNECTION_STRING=InstrumentationKey=...
```

### Index Compliance Documents

Before running audits, populate the knowledge base with compliance rules:

```bash
# Add PDF documents to backend/data/
uv run python backend/scripts/index_documents.py
```

### Run a CLI Audit

```bash
uv run python main.py
```

### Start the API Server

```bash
uv run uvicorn backend.src.api.server:app --reload --port 8000
```

Access the interactive API docs at: http://localhost:8000/docs

Example API request:

```bash
curl -X POST http://localhost:8000/audit \
  -H "Content-Type: application/json" \
  -d '{"video_url": "https://youtu.be/example"}'
```

## Project Structure

```
compliance_ai/
├── main.py                      # CLI entry point
├── pyproject.toml               # Dependencies and project config
├── backend/
│   ├── src/
│   │   ├── api/
│   │   │   ├── server.py        # FastAPI REST API
│   │   │   └── telemetry.py     # Azure Monitor setup
│   │   ├── graph/
│   │   │   ├── workflow.py      # LangGraph DAG definition
│   │   │   ├── nodes.py         # Processing nodes (ingestion, analysis)
│   │   │   └── __init__.py
│   │   ├── models/
│   │   │   └── schemas.py       # Pydantic and state schemas
│   │   └── services/
│   │       └── video_indexer.py # Azure Video Indexer client
│   └── scripts/
│       └── index_documents.py   # RAG knowledge base indexer
```

## How It Works

### 1. Video Ingestion Node

- Downloads YouTube video using `yt-dlp`
- Uploads to Azure Video Indexer
- Polls for processing completion
- Extracts transcript (speech-to-text) and OCR (on-screen text)

### 2. Compliance Analysis Node (RAG)

- Queries Azure AI Search with transcript + OCR as context
- Retrieves top 3 relevant compliance rules
- Constructs prompt with rules + video content
- Azure OpenAI analyzes for violations
- Returns structured JSON with findings

### 3. Workflow Orchestration

LangGraph manages the stateful flow:
- Data passes through nodes in a DAG
- Each node updates specific state fields
- Errors are collected without crashing the pipeline
- Final state contains complete audit results

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API info |
| `/health` | GET | Health check |
| `/audit` | POST | Trigger compliance audit |
| `/docs` | GET | Interactive Swagger UI |

### Example Response

```json
{
  "session_id": "ce6c43bb-c71a-4f16-a377-8b493502fee2",
  "video_id": "vid_ce6c43bb",
  "status": "FAIL",
  "final_report": "Video contains 2 critical violations of FTC disclosure requirements.",
  "compliance_results": [
    {
      "category": "FTC Disclosure",
      "severity": "CRITICAL",
      "description": "No sponsorship disclosure in first 30 seconds"
    },
    {
      "category": "Misleading Claims",
      "severity": "WARNING",
      "description": "Unverified performance claim at 01:23"
    }
  ]
}
```

## Development

### Running Tests

```bash
uv run pytest tests/
```

### Code Formatting

```bash
uv run black backend/ main.py
uv run ruff check backend/ main.py
```

## License

MIT License - See LICENSE file for details.

## Author

Built as a demonstration of AI engineering best practices with LangGraph, RAG, and Azure services.
