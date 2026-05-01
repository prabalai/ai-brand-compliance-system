"""
Document indexing script for the RAG knowledge base.

Reads PDF compliance documents, chunks them, generates embeddings,
and uploads to Azure AI Search for vector similarity retrieval.

Usage:
    uv run python backend/scripts/index_documents.py
"""

import os
import glob
import logging
from dotenv import load_dotenv

load_dotenv(override=True)

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("indexer")


def index_documents() -> None:
    """
    Index PDF documents from backend/data/ into Azure AI Search.

    Process:
    1. Load PDFs using PyPDFLoader
    2. Split into 1000-char chunks with 200-char overlap
    3. Generate embeddings with Azure OpenAI
    4. Upload to Azure AI Search vector index
    """
    # Resolve paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(script_dir, "../../data")

    # Validate environment
    required_vars = [
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_API_KEY",
        "AZURE_SEARCH_INDEX_NAME",
    ]

    missing = [v for v in required_vars if not os.getenv(v)]
    if missing:
        logger.error(f"Missing environment variables: {missing}")
        return

    logger.info(f"Azure OpenAI Endpoint: {os.getenv('AZURE_OPENAI_ENDPOINT')}")
    logger.info(f"Azure Search Endpoint: {os.getenv('AZURE_SEARCH_ENDPOINT')}")
    logger.info(f"Index Name: {os.getenv('AZURE_SEARCH_INDEX_NAME')}")

    # Initialize embeddings
    try:
        embeddings = AzureOpenAIEmbeddings(
            azure_deployment=os.getenv(
                "AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small"
            ),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
        )
        logger.info("Embeddings model initialized")
    except Exception as e:
        logger.error(f"Failed to initialize embeddings: {e}")
        return

    # Initialize vector store
    try:
        index_name = os.getenv("AZURE_SEARCH_INDEX_NAME")
        vector_store = AzureSearch(
            azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
            azure_search_key=os.getenv("AZURE_SEARCH_API_KEY"),
            index_name=index_name,
            embedding_function=embeddings.embed_query,
        )
        logger.info(f"Vector store initialized: {index_name}")
    except Exception as e:
        logger.error(f"Failed to initialize Azure Search: {e}")
        return

    # Find PDFs
    pdf_files = glob.glob(os.path.join(data_dir, "*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDFs found in {data_dir}")
        return

    logger.info(f"Found {len(pdf_files)} PDFs: {[os.path.basename(f) for f in pdf_files]}")

    # Process documents
    all_chunks = []
    for pdf_path in pdf_files:
        try:
            logger.info(f"Processing: {os.path.basename(pdf_path)}")
            loader = PyPDFLoader(pdf_path)
            docs = loader.load()

            splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
            )
            chunks = splitter.split_documents(docs)

            for chunk in chunks:
                chunk.metadata["source"] = os.path.basename(pdf_path)

            all_chunks.extend(chunks)
            logger.info(f"  -> {len(chunks)} chunks created")

        except Exception as e:
            logger.error(f"Error processing {pdf_path}: {e}")

    # Upload to Azure
    if all_chunks:
        logger.info(f"Uploading {len(all_chunks)} chunks to Azure AI Search...")
        try:
            vector_store.add_documents(documents=all_chunks)
            logger.info("Indexing complete!")
            logger.info(f"Total chunks indexed: {len(all_chunks)}")
        except Exception as e:
            logger.error(f"Upload failed: {e}")
    else:
        logger.warning("No documents to index")


if __name__ == "__main__":
    index_documents()
