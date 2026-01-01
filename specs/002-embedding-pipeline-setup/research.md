# Research and Decisions: Embedding Pipeline

This document records the technical decisions made for the Embedding Pipeline feature based on the user's request.

## Technology Stack

- **Language**: Python 3.11+ was chosen for its extensive support for data processing and AI/ML libraries.
- **Package Manager**: `uv` will be used as requested by the user for a fast and modern Python packaging experience.
- **Embedding Generation**: The `cohere` Python client will be used to connect to the Cohere API for generating embeddings.
- **Vector Storage**: The `qdrant-client` Python package will be used to interact with a Qdrant vector database.
- **Text Extraction**: The `beautifulsoup4` library will be used for parsing HTML and extracting text, although the primary source is markdown. `requests` is included for completeness if any URL fetching is needed in the future, but the current implementation will focus on local files.

## Data Source

- **Source**: The pipeline will process local files from the repository.
- **Location**: Based on the project structure, the markdown files from `001-physical-ai-book-spec/docs` will be used as the primary source of content.
- **URL Crawling**: The initial idea of crawling deployed URLs has been discarded in favor of using local files, as per the user's clarification. This simplifies the process and removes the need for web fetching and complex HTML cleaning.

## System Design

- **Architecture**: A single-file script (`main.py`) will be used as requested. This is suitable for a simple, linear pipeline and makes the code easy to understand and execute.
- **Functions**: The script will be structured with the following functions as per the user's request:
    - `get_all_urls()`: This function will be adapted to `get_all_file_paths()` to reflect the change from URLs to local files. It will find all markdown files in the `docs` directory.
    - `extract_text_from_url()`: This will be `extract_text_from_file()`.
    - `chunk_text()`: This function will handle the text chunking. The user also specified `chunk_text_from_url`, which is redundant, so I will only implement `chunk_text`.
    - `embed()`: To generate embeddings.
    - `create_collection()`: To create a Qdrant collection.
    - `save_chunk_to_qdrant()`: To save the chunks and their embeddings.
    - A `main()` function will orchestrate the calls to these functions.
