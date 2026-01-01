import os
import sys
from typing import List, Dict, Optional
from dotenv import load_dotenv
import cohere
from qdrant_client import QdrantClient
from qdrant_client.http import models

# Load environment variables
load_dotenv()

# Configuration constants - matching the existing pipeline
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")  # Only needed for cloud instances

# Extract API key from URL if it's a cloud instance
from urllib.parse import urlparse
parsed_url = urlparse(QDRANT_URL)
is_cloud = parsed_url.scheme == 'https'
api_key = QDRANT_API_KEY if is_cloud else None

# Cohere embedding configuration
COHERE_EMBEDDING_MODEL = "embed-english-v3.0"
COHERE_EMBEDDING_DIMENSION = 1024

# Collection name - same as in main.py
COLLECTION_NAME = "docusaurus_docs"

def initialize_qdrant_client():
    """
    Initialize Qdrant client with the same configuration as the ingestion pipeline.
    """
    try:
        qdrant_client = QdrantClient(
            url=QDRANT_URL,
            api_key=api_key,
            prefer_grpc=False  # Set to True if using Qdrant Cloud
        )
        return qdrant_client
    except Exception as e:
        print(f"Error initializing Qdrant client: {e}")
        return None


def validate_collection(qdrant_client: QdrantClient) -> bool:
    """
    Validate that the collection exists and has stored vectors.
    """
    try:
        # Get collection info
        collection_info = qdrant_client.get_collection(COLLECTION_NAME)

        print(f"Collection '{COLLECTION_NAME}' exists.")
        print(f"Points count: {collection_info.points_count}")
        print(f"Vector size: {collection_info.config.params.vectors.size}")
        print(f"Distance: {collection_info.config.params.vectors.distance}")

        # Validate collection configuration matches expected values
        if collection_info.config.params.vectors.size != COHERE_EMBEDDING_DIMENSION:
            print(f"Warning: Expected vector size {COHERE_EMBEDDING_DIMENSION}, got {collection_info.config.params.vectors.size}")
            return False

        if collection_info.config.params.vectors.distance != models.Distance.COSINE:
            print(f"Warning: Expected distance COSINE, got {collection_info.config.params.vectors.distance}")
            return False

        if collection_info.points_count == 0:
            print("Warning: Collection is empty - no vectors stored")
            return False

        print("Collection validation passed!")
        return True

    except Exception as e:
        print(f"Error validating collection '{COLLECTION_NAME}': {e}")
        return False


def get_collection_info(qdrant_client: QdrantClient):
    """
    Get and display detailed information about the collection.
    """
    try:
        collection_info = qdrant_client.get_collection(COLLECTION_NAME)
        print(f"\nCollection Info:")
        print(f"- Name: {collection_info.config.params.vectors_config}")
        print(f"- Points Count: {collection_info.points_count}")
        print(f"- Vector Size: {collection_info.config.params.vectors.size}")
        print(f"- Distance: {collection_info.config.params.vectors.distance}")

        # Sample a few points to verify structure
        if collection_info.points_count > 0:
            sample_points = qdrant_client.scroll(
                collection_name=COLLECTION_NAME,
                limit=1,
                with_payload=True,
                with_vectors=False
            )

            if sample_points[0]:
                sample_point = sample_points[0]
                print(f"- Sample Point Payload Keys: {list(sample_point.payload.keys())}")

    except Exception as e:
        print(f"Error getting collection info: {e}")


def embed_query(query: str) -> Optional[List[float]]:
    """
    Convert a user query text to embedding using Cohere.
    Uses the same model and configuration as the ingestion pipeline.
    """
    if not COHERE_API_KEY:
        print("Error: COHERE_API_KEY not set in .env file")
        return None

    try:
        co = cohere.Client(COHERE_API_KEY)
        response = co.embed(
            texts=[query],
            model=COHERE_EMBEDDING_MODEL,
            input_type="search_query"  # Using search_query for user queries
        )
        return response.embeddings[0]  # Return the first (and only) embedding
    except Exception as e:
        print(f"Error generating query embedding: {e}")
        return None


def search_similar_chunks(qdrant_client: QdrantClient, query: str, top_k: int = 5) -> List[Dict]:
    """
    Perform top-k similarity search in Qdrant using the query embedding.
    Returns the most relevant text chunks with their metadata and scores.
    """
    # Generate embedding for the query
    query_embedding = embed_query(query)
    if query_embedding is None:
        return []

    try:
        # Perform search in Qdrant
        search_results = qdrant_client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_embedding,
            limit=top_k,
            with_payload=True
        )

        # Format results
        results = []
        for result in search_results:
            result_dict = {
                "text": result.payload.get("text", ""),
                "score": result.score,
                "metadata": result.payload,
                "source_url": result.payload.get("source_url", "N/A"),
                "chunk_number": result.payload.get("chunk_number", "N/A"),
                "source_title": result.payload.get("source_title", "N/A")
            }
            results.append(result_dict)

        return results

    except Exception as e:
        print(f"Error performing similarity search: {e}")
        return []


def validate_result_content(result: Dict) -> bool:
    """
    Validate that a single result contains proper content and metadata.
    """
    # Check that text content exists and is not empty
    if not result.get("text") or not result["text"].strip():
        print("Validation failed: Result has empty or missing text content")
        return False

    # Check that metadata exists
    if not result.get("metadata"):
        print("Validation failed: Result has missing metadata")
        return False

    # Check for required metadata fields
    required_fields = ["source_url"]
    for field in required_fields:
        if field not in result["metadata"]:
            print(f"Validation failed: Result missing required metadata field: {field}")
            return False

    # Check that source URL is valid
    source_url = result.get("source_url", "N/A")
    if source_url == "N/A" or not source_url.strip():
        print("Validation failed: Result has invalid or missing source URL")
        return False

    return True


def validate_search_results(results: List[Dict]) -> bool:
    """
    Validate a list of search results to ensure they meet quality standards.
    """
    if not results:
        print("Validation failed: No results returned from search")
        return False

    valid_count = 0
    for i, result in enumerate(results):
        if validate_result_content(result):
            valid_count += 1
        else:
            print(f"Result {i+1} failed validation")

    print(f"Validation summary: {valid_count}/{len(results)} results passed validation")
    return valid_count > 0


def display_results(results: List[Dict], query: str):
    """
    Display search results in a formatted way for validation.
    """
    print(f"\n" + "="*80)
    print(f"QUERY: {query}")
    print("="*80)

    if not results:
        print("No results found for the query.")
        return

    for i, result in enumerate(results, 1):
        print(f"\n--- Result {i} (Score: {result['score']:.4f}) ---")
        print(f"Source URL: {result['source_url']}")
        print(f"Source Title: {result['source_title']}")
        print(f"Chunk Number: {result['chunk_number']}")
        print(f"Content Preview: {result['text'][:200]}...")
        if len(result['text']) > 200:
            print(f"... (truncated, total {len(result['text'])} chars)")
        print("-" * 40)


def run_test_queries(qdrant_client: QdrantClient):
    """
    Run a series of test queries to validate the retrieval pipeline.
    """
    test_queries = [
        "What is the main topic of the book?",
        "Explain the key concepts",
        "Tell me about important features",
        "How to get started",
        "What are the core principles"
    ]

    print("Running test queries to validate the retrieval pipeline...\n")

    all_valid = True
    for i, query in enumerate(test_queries, 1):
        print(f"Test Query {i}: {query}")
        results = search_similar_chunks(qdrant_client, query, top_k=3)

        if results:
            display_results(results[:1], f"Test Query {i}: {query}")  # Show only first result for brevity
            valid = validate_search_results(results)
            if not valid:
                all_valid = False
        else:
            print("No results returned for this query.")
            all_valid = False
        print("\n" + "-"*50 + "\n")

    return all_valid


def interactive_query_interface(qdrant_client: QdrantClient):
    """
    Interactive interface for users to test queries manually.
    """
    print("\n" + "="*80)
    print("INTERACTIVE QUERY INTERFACE")
    print("Enter your queries to test the retrieval pipeline.")
    print("Type 'quit' or 'exit' to end the session.")
    print("Type 'test' to run predefined test queries.")
    print("="*80)

    while True:
        query = input("\nEnter your query (or 'quit' to exit): ").strip()

        if query.lower() in ['quit', 'exit', 'q']:
            print("Exiting interactive query interface.")
            break

        if query.lower() == 'test':
            run_test_queries(qdrant_client)
            continue

        if not query:
            print("Please enter a valid query.")
            continue

        # Perform search
        results = search_similar_chunks(qdrant_client, query, top_k=5)

        # Display results
        display_results(results, query)

        # Validate results
        if results:
            print(f"\nValidation: {len(results)} results returned.")
            validate_search_results(results)
        else:
            print("\nNo results found for this query.")


def validate_pipeline_end_to_end() -> bool:
    """
    Validate the entire retrieval pipeline end-to-end.
    """
    print("Validating the entire retrieval pipeline end-to-end...\n")

    # 1. Initialize Qdrant client
    print("1. Initializing Qdrant client...")
    qdrant_client = initialize_qdrant_client()
    if not qdrant_client:
        print("❌ Failed to initialize Qdrant client")
        return False
    print("✅ Qdrant client initialized successfully")

    # 2. Validate collection
    print("\n2. Validating collection...")
    if not validate_collection(qdrant_client):
        print("❌ Collection validation failed")
        return False
    print("✅ Collection validation passed")

    # 3. Get collection info
    print("\n3. Getting collection info...")
    get_collection_info(qdrant_client)
    print("✅ Collection info retrieved")

    # 4. Test a sample query
    print("\n4. Testing sample query...")
    sample_query = "test query for validation"
    results = search_similar_chunks(qdrant_client, sample_query, top_k=1)

    if not results:
        print("⚠️  No results returned for sample query (this may be normal if collection is empty)")
    else:
        print("✅ Sample query executed successfully")
        print(f"✅ Returned {len(results)} results")

        # 5. Validate results
        print("\n5. Validating results...")
        if validate_search_results(results):
            print("✅ Results validation passed")
        else:
            print("❌ Results validation failed")
            return False

    print("\n✅ End-to-end pipeline validation completed successfully!")
    return True


def main():
    """
    Main function to run the retrieval validation pipeline.
    """
    print("🔍 Qdrant Retrieval and Pipeline Validation Tool")
    print("="*60)

    # Initialize Qdrant client
    qdrant_client = initialize_qdrant_client()
    if not qdrant_client:
        print("❌ Failed to connect to Qdrant. Please check your configuration in .env file.")
        sys.exit(1)

    print("✅ Successfully connected to Qdrant")

    # Validate collection
    if not validate_collection(qdrant_client):
        print("❌ Collection validation failed. Please ensure the 'docusaurus_docs' collection exists and has data.")
        sys.exit(1)

    # Get collection info
    get_collection_info(qdrant_client)

    # Ask user for mode of operation
    print("\nSelect mode of operation:")
    print("1. Run test queries to validate pipeline")
    print("2. Interactive query interface")
    print("3. End-to-end pipeline validation")
    print("4. All of the above")

    try:
        choice = input("\nEnter your choice (1-4) or press Enter for interactive mode [2]: ").strip()

        if not choice:
            choice = '2'  # Default to interactive mode

        if choice == '1':
            # Run test queries
            success = run_test_queries(qdrant_client)
            if success:
                print("\n✅ All test queries completed successfully!")
            else:
                print("\n❌ Some test queries failed validation.")

        elif choice == '2':
            # Interactive query interface
            interactive_query_interface(qdrant_client)

        elif choice == '3':
            # End-to-end validation
            success = validate_pipeline_end_to_end()
            if success:
                print("\n✅ End-to-end validation completed successfully!")
            else:
                print("\n❌ End-to-end validation failed.")

        elif choice == '4':
            # Run all validations
            print("\n" + "="*60)
            print("RUNNING ALL VALIDATIONS")
            print("="*60)

            # Test queries
            print("\n1. Running test queries...")
            run_test_queries(qdrant_client)

            # End-to-end validation
            print("\n2. Running end-to-end validation...")
            validate_pipeline_end_to_end()

            # Interactive mode
            print("\n3. Starting interactive mode...")
            interactive_query_interface(qdrant_client)

        else:
            print("Invalid choice. Starting interactive mode...")
            interactive_query_interface(qdrant_client)

    except KeyboardInterrupt:
        print("\n\nOperation interrupted by user.")
    except Exception as e:
        print(f"\nAn error occurred: {e}")
        sys.exit(1)

    print("\n✅ Retrieval validation completed!")


if __name__ == "__main__":
    main()