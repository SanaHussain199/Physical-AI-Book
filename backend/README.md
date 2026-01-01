# Docusaurus Documentation Embedding Pipeline

This script crawls Docusaurus documentation websites, generates embeddings using Cohere models, and stores them in a Qdrant vector database for retrieval-augmented generation (RAG).

## Features

- **Docusaurus-Specific Crawling**: Efficiently crawls Docusaurus documentation sites
- **Content Extraction**: Extracts clean text content while removing navigation, headers, and footers
- **Smart Text Chunking**: Splits content into manageable chunks preserving sentence boundaries
- **Cohere Embeddings**: Uses Cohere's high-quality embedding models
- **Qdrant Integration**: Stores embeddings in a vector database with proper indexing

## Prerequisites

- Python 3.12+
- Cohere API Key
- Qdrant (local instance or cloud)

## Installation

### Using uv (Recommended)

First, install `uv` if you haven't already:

```bash
pip install uv
```

Then install the project dependencies:

```bash
cd backend
uv pip install -r requirements.txt
```

Or install and run the project directly:

```bash
uv pip install -e .
```

### Alternative Installation Methods

Using pip:

```bash
pip install -r requirements.txt
```

## Configuration

1. Create a `.env` file in the backend directory:

```bash
cp .env.example .env
```

2. Update the `.env` file with your credentials:

```env
COHERE_API_KEY="your-cohere-api-key-here"
QDRANT_URL="http://localhost:6333"  # For local instance
# For Qdrant Cloud, use: https://your-cluster-url.gcp.qdrant.tech
QDRANT_API_KEY="your-qdrant-api-key-here"  # Only needed for cloud instances
DOCUSAURUS_BASE_URL="https://your-docusaurus-site.com"
```

## Usage

Run the embedding pipeline:

```bash
python main.py
```

The script will:
1. Create a Qdrant collection named "docusaurus_docs"
2. Crawl all pages from the specified Docusaurus URL
3. Extract and clean text content from each page
4. Chunk the text into smaller segments
5. Generate embeddings using Cohere
6. Store the embeddings in Qdrant with metadata

## Architecture

- `fetch_urls()`: Discovers all URLs using sitemap.xml (with fallback to crawling)
- `extract_and_clean_text()`: Extracts clean content from each page
- `chunk_text()`: Splits content into appropriately sized chunks
- `generate_embeddings()`: Generates vector embeddings using Cohere
- `store_embeddings()`: Stores embeddings in Qdrant database

## Troubleshooting

- **Rate Limiting**: The crawler includes delays between requests to be respectful to the server
- **Empty Content**: Pages without main content areas will be skipped
- **Connection Issues**: Ensure Qdrant is running and accessible
- **API Keys**: Verify your Cohere and Qdrant API keys are correct

## Customization

- **Chunk Size**: Modify `chunk_size` parameter in `chunk_text()` function
- **Chunk Overlap**: Adjust `overlap` parameter for better context continuity
- **Crawling Depth**: Modify the URL discovery logic in `fetch_urls()`
- **Content Selectors**: Update CSS selectors in `extract_and_clean_text()` for different themes