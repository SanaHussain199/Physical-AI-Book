# Quickstart: Embedding Pipeline

This guide explains how to set up the environment and run the embedding pipeline.

## 1. Setup Environment

### Create Project Directory

Create a `backend` directory in the root of the repository.

```bash
mkdir backend
```

### Create Virtual Environment

It is recommended to use a virtual environment. With `uv`, you can create and activate it as follows:

```bash
cd backend
uv venv
source .venv/bin/activate  # On Windows, use `.venv\Scripts\activate`
```

### Install Dependencies

Install the required Python packages using `uv`:

```bash
uv pip install cohere qdrant-client beautifulsoup4 requests
```

## 2. Configuration

### Environment Variables

The pipeline requires API keys for Cohere. Create a `.env` file in the `backend` directory and add your Cohere API key:

```
COHERE_API_KEY="your_cohere_api_key"
```

The Qdrant client can be configured to use a local instance or a cloud-based one. By default, it will try to connect to a local instance at `localhost:6333`. If you are using a cloud-based Qdrant, you will need to set the `QDRANT_URL` and `QDRANT_API_KEY` environment variables.

## 3. Create `main.py`

Create a file named `main.py` inside the `backend` directory and add the Python code for the pipeline.

## 4. Run the Pipeline

Execute the script from within the `backend` directory:

```bash
python main.py
```

The script will find all markdown files in the `001-physical-ai-book-spec/docs` directory, process them, and upsert the embeddings into your Qdrant collection.
