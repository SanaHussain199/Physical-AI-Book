# Tasks: Embedding Pipeline

**Input**: Design documents from `/specs/002-embedding-pipeline-setup/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, quickstart.md

**Organization**: Tasks are grouped by logical phases and user stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Include exact file paths in descriptions

## Phase 1: Setup & Environment

**Purpose**: Project initialization and basic structure

- [ ] T001 Create `backend` directory in the repository root.
- [ ] T002 Navigate into `backend` directory.
- [ ] T003 Initialize a Python virtual environment using `uv` (`uv venv`).
- [ ] T004 Install required Python packages using `uv` (`uv pip install cohere qdrant-client beautifulsoup4 requests`).
- [ ] T005 Create `main.py` file in the `backend` directory.
- [ ] T006 Create `.env` file in the `backend` directory for Cohere API key.

## Phase 2: Foundational Components (P1 - Text Extraction and Embedding)

**Purpose**: Core infrastructure for text extraction, embedding, and Qdrant interaction. This phase directly implements User Story 1.

### Implementation for User Story 1

- [x] T007 [US1] Implement `create_collection(name="rag_embedding")` function in `backend/main.py`. This function should connect to Qdrant and create a new collection if it doesn't exist.
- [x] T008 [US1] Implement `get_all_file_paths()` function in `backend/main.py`. This function should traverse the `001-physical-ai-book-spec/docs` directory and return a list of all markdown (`.md` or `.mdx`) and text (`.txt`) file paths.
- [x] T009 [US1] Implement `extract_text_from_file(file_path)` function in `backend/main.py`. This function should read the content of the given file path.
- [x] T010 [US1] Implement `chunk_text(text)` function in `backend/main.py`. This function should take the extracted text and split it into smaller, manageable chunks suitable for embedding. Consider using a simple paragraph or sentence splitter for now.
- [x] T011 [US1] Implement `embed(text_chunks)` function in `backend/main.py`. This function should take a list of text chunks, connect to the Cohere API using the API key from `.env`, and return their corresponding vector embeddings.
- [x] T012 [US1] Implement `save_chunk_to_qdrant(text_chunk, embedding, metadata)` function in `backend/main.py`. This function should save the text chunk, its embedding, and associated metadata (source file path, chunk number) into the Qdrant collection.
- [x] T013 [US1] Implement the `main()` function in `backend/main.py` to orchestrate the entire pipeline:
    - Call `create_collection()`.
    - Call `get_all_file_paths()`.
    - Loop through each file path:
        - Call `extract_text_from_file()`.
        - Call `chunk_text()`.
        - Call `embed()` for the chunks.
        - Call `save_chunk_to_qdrant()` for each chunk.
- [x] T014 [US1] Add basic error handling and logging to `main.py` for API calls and file operations.

## Phase 3: Text Cleaning (P2 - User Story 2)

**Purpose**: Enhance text extraction by cleaning irrelevant content.

### Implementation for User Story 2

- [x] T015 [US2] Modify `extract_text_from_file(file_path)` in `backend/main.py` to include cleaning logic. This should remove Docusaurus-specific boilerplate (e.g., sidebars, navigation) if applicable (for `.mdx` files, this might involve stripping markdown directives or HTML components). For plain markdown, focus on removing frontmatter or other non-content sections.

## Phase 4: Testing

**Purpose**: Ensure the pipeline functions correctly and reliably.

- [x] T016 Create `tests` directory in the repository root.
- [x] T017 Create `tests/test_main.py`.
- [x] T018 Implement unit tests for `get_all_file_paths()`, ensuring it correctly identifies markdown/text files.
- [x] T019 Implement unit tests for `extract_text_from_file()`, verifying proper text extraction and cleaning.
- [x] T020 Implement unit tests for `chunk_text()`, validating chunking logic.
- [x] T021 Implement integration tests for `embed()` (mocking Cohere API calls) and `save_chunk_to_qdrant()` (mocking Qdrant client).
- [x] T022 Implement an end-to-end integration test that runs the `main()` function with a small set of dummy files and verifies successful collection creation and data upsertion in Qdrant (using a temporary Qdrant instance or mocking).
