import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from dotenv import load_dotenv
import cohere
from qdrant_client import QdrantClient, models
import uuid
import time
from typing import List, Dict, Optional
import xml.etree.ElementTree as ET

load_dotenv()
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

# Extract API key from URL if it's a cloud instance
parsed_url = urlparse(QDRANT_URL)
is_cloud = parsed_url.scheme == 'https'
api_key = os.getenv("QDRANT_API_KEY") if is_cloud else None

COHERE_EMBEDDING_MODEL = "embed-english-v3.0"
COHERE_EMBEDDING_DIMENSION = 1024

def create_collection(qdrant_client: QdrantClient, collection_name: str, vector_size: int = COHERE_EMBEDDING_DIMENSION):
    """
    Connects to Qdrant and creates a new collection if it doesn't exist.
    """
    try:
        qdrant_client.recreate_collection(
            collection_name=collection_name,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )
        print(f"Collection '{collection_name}' created or re-created successfully.")
    except Exception as e:
        print(f"Error creating collection '{collection_name}': {e}")

def is_valid_url(url: str) -> bool:
    """
    Check if a URL is valid and properly formatted.
    """
    parsed = urlparse(url)
    return bool(parsed.netloc) and bool(parsed.scheme)

def fetch_urls(base_url: str) -> List[str]:
    """
    Fetches all URLs from a Docusaurus site using sitemap.xml.
    """
    urls = set()

    # Try to get URLs from sitemap.xml first
    sitemap_url = base_url.rstrip('/') + '/sitemap.xml'
    print(f"Attempting to fetch sitemap from: {sitemap_url}")

    try:
        response = requests.get(sitemap_url, timeout=10)
        response.raise_for_status()

        # Parse the sitemap XML
        root = ET.fromstring(response.content)

        # Handle both regular sitemap and sitemap index
        if root.tag.endswith('sitemapindex'):
            # This is a sitemap index, get individual sitemaps
            for sitemap in root.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}sitemap/{http://www.sitemaps.org/schemas/sitemap/0.9}loc'):
                sitemap_loc = sitemap.text
                print(f"Processing sitemap: {sitemap_loc}")

                sitemap_response = requests.get(sitemap_loc, timeout=10)
                sitemap_response.raise_for_status()

                sitemap_root = ET.fromstring(sitemap_response.content)
                for url in sitemap_root.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc'):
                    urls.add(url.text)
        else:
            # This is a regular sitemap
            for url in root.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc'):
                urls.add(url.text)

    except Exception as e:
        print(f"Could not fetch or parse sitemap.xml: {e}")
        print("Falling back to crawling approach...")

        # Fallback to crawling if sitemap is not available
        visited = set()
        to_visit = [base_url]

        print(f"Starting to crawl: {base_url}")

        while to_visit:
            current_url = to_visit.pop(0)

            if current_url in visited or not is_valid_url(current_url):
                continue

            visited.add(current_url)

            try:
                response = requests.get(current_url, timeout=10)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, 'html.parser')

                # Extract text content from the page
                if soup.find('main') or soup.find('article') or soup.find('[role="main"]'):
                    urls.add(current_url)
                else:
                    # Check if it's a documentation page based on common Docusaurus selectors
                    content_selectors = [
                        '.markdown', '.doc-content', '.theme-doc-markdown',
                        '.container', '.main-wrapper', '.docItemContainer'
                    ]

                    has_content = any(soup.select(selector) for selector in content_selectors)
                    if has_content:
                        urls.add(current_url)

                # Find all links on the page
                for link in soup.find_all('a', href=True):
                    href = link['href']
                    absolute_url = urljoin(current_url, href)

                    # Only follow links within the same domain
                    if urlparse(absolute_url).netloc == urlparse(base_url).netloc:
                        if absolute_url not in visited and absolute_url.startswith(base_url):
                            to_visit.append(absolute_url)

            except Exception as e:
                print(f"Error crawling {current_url}: {e}")

            # Be respectful to the server
            time.sleep(0.1)

    # Filter URLs to only include those from the same domain and likely to be documentation pages
    base_domain = urlparse(base_url).netloc
    filtered_urls = []

    for url in urls:
        parsed = urlparse(url)
        if parsed.netloc == base_domain:
            # Check if it's likely a documentation page (not an image, PDF, etc.)
            path = parsed.path.lower()
            if not any(path.endswith(ext) for ext in ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.css', '.js', '.ico']):
                filtered_urls.append(url)

    print(f"Found {len(filtered_urls)} URLs to process from sitemap/crawling.")
    return filtered_urls

def extract_and_clean_text(url: str) -> str:
    """
    Extracts clean text content from a Docusaurus webpage.
    """
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')

        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'advertisement', 'iframe']):
            element.decompose()

        # Focus on main content areas typical in Docusaurus sites
        content_selectors = [
            'main', 'article', '[role="main"]', '.markdown', '.doc-content',
            '.theme-doc-markdown', '.container', '.main-wrapper', '.docItemContainer'
        ]

        content = None
        for selector in content_selectors:
            content = soup.select_one(selector)
            if content:
                break

        if not content:
            # If no specific content area found, try to get the main content
            content = soup.find('body')

        if content:
            # Get text and clean it up
            text = content.get_text(separator='\n', strip=True)
            # Remove extra whitespace
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            return '\n'.join(lines)
        else:
            return ""

    except Exception as e:
        print(f"Error extracting text from {url}: {e}")
        return ""

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Splits the input text into smaller, manageable chunks using a sliding window approach.
    """
    if not text:
        return []

    # Split text into sentences to avoid breaking in the middle of sentences
    sentences = text.split('. ')
    chunks = []
    current_chunk = ""

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # Check if adding the sentence would exceed chunk size
        if len(current_chunk) + len(sentence) <= chunk_size:
            current_chunk += ". " + sentence if current_chunk else sentence
        else:
            # If current chunk is not empty, save it
            if current_chunk:
                chunks.append(current_chunk)

            # If the sentence itself is larger than chunk_size, split it
            if len(sentence) > chunk_size:
                # Split the long sentence into smaller parts
                parts = [sentence[i:i + chunk_size] for i in range(0, len(sentence), chunk_size)]
                for i, part in enumerate(parts):
                    if i == len(parts) - 1:  # Last part
                        current_chunk = part
                    else:
                        chunks.append(part)
            else:
                current_chunk = sentence

    # Add the last chunk if it exists
    if current_chunk:
        chunks.append(current_chunk)

    # Apply overlap if specified
    if overlap > 0 and len(chunks) > 1:
        final_chunks = []
        for i, chunk in enumerate(chunks):
            if i > 0 and len(chunk) > overlap:
                # Add overlap from the previous chunk
                overlap_text = chunks[i-1][-overlap:]
                chunk = overlap_text + " " + chunk
            final_chunks.append(chunk)
        return final_chunks

    return chunks

def generate_embeddings(texts: List[str]) -> List[List[float]]:
    """
    Generates embeddings for a list of text chunks using the Cohere API.
    """
    if not COHERE_API_KEY:
        print("Error: COHERE_API_KEY not set in .env file.")
        return []

    if not texts:
        return []

    try:
        co = cohere.Client(COHERE_API_KEY)
        response = co.embed(
            texts=texts,
            model=COHERE_EMBEDDING_MODEL,
            input_type="search_document"  # More appropriate for RAG use case
        )
        return response.embeddings
    except Exception as e:
        print(f"Error generating embeddings: {e}")
        return []

def store_embeddings(embeddings: List[List[float]], texts: List[str], metadata_list: List[Dict]):
    """
    Stores embeddings and their associated text and metadata in Qdrant.
    """
    if not embeddings or not texts or not metadata_list:
        print("Error: embeddings, texts, or metadata_list is empty.")
        return

    try:
        qdrant_client = QdrantClient(
            url=QDRANT_URL,
            api_key=api_key,
            prefer_grpc=False  # Set to True if using Qdrant Cloud
        )

        points = []
        for i, (embedding, text, metadata) in enumerate(zip(embeddings, texts, metadata_list)):
            points.append(models.PointStruct(
                id=str(uuid.uuid4()),
                vector=embedding,
                payload={"text": text, **metadata}
            ))

        qdrant_client.upsert(
            collection_name="docusaurus_docs",
            points=points
        )
        print(f"Successfully stored {len(points)} embeddings in Qdrant.")
    except Exception as e:
        print(f"Error storing embeddings in Qdrant: {e}")

def setup_qdrant_collection():
    """
    Initialize the Qdrant collection for storing embeddings.
    """
    qdrant_client = QdrantClient(
        url=QDRANT_URL,
        api_key=api_key,
        prefer_grpc=False  # Set to True if using Qdrant Cloud
    )

    create_collection(qdrant_client, "docusaurus_docs")
    return qdrant_client

def main():
    """
    Main function that orchestrates the complete URL ingestion and embedding pipeline.
    """
    # Configuration
    BASE_URL = os.getenv("DOCUSAURUS_BASE_URL", "https://your-docusaurus-site.com")  # Set this in your .env

    if not BASE_URL or BASE_URL == "https://your-docusaurus-site.com":
        print("Please set DOCUSAURUS_BASE_URL in your .env file")
        return

    print("Starting URL ingestion and embedding pipeline...")

    # 1. Setup Qdrant collection
    qdrant_client = setup_qdrant_collection()
    print("Qdrant collection setup completed.")

    # 2. Fetch URLs from the Docusaurus site
    urls = fetch_urls(BASE_URL)
    print(f"Crawling {len(urls)} pages...")

    processed_count = 0
    total_chunks = 0

    for i, url in enumerate(urls):
        print(f"Processing URL {i+1}/{len(urls)}: {url}")

        # 3. Extract and clean text from webpage
        text = extract_and_clean_text(url)
        if not text:
            print(f"  No content extracted from {url}")
            continue

        # 4. Chunk the text
        chunks = chunk_text(text)
        if not chunks:
            print(f"  No chunks created from {url}")
            continue

        print(f"  Created {len(chunks)} chunks")

        # 5. Generate embeddings for the chunks
        embeddings = generate_embeddings(chunks)
        if not embeddings:
            print(f"  Failed to generate embeddings for {url}")
            continue

        # 6. Prepare metadata for each chunk
        metadata_list = []
        for j in range(len(chunks)):
            metadata = {
                "source_url": url,
                "chunk_number": j,
                "source_title": urlparse(url).path.replace('/', ' ').strip()
            }
            metadata_list.append(metadata)

        # 7. Store embeddings in Qdrant
        store_embeddings(embeddings, chunks, metadata_list)

        processed_count += 1
        total_chunks += len(chunks)
        print(f"  Stored {len(chunks)} chunks from {url} to Qdrant")

    print(f"Pipeline execution completed.")
    print(f"Processed {processed_count}/{len(urls)} URLs successfully.")
    print(f"Stored a total of {total_chunks} text chunks with embeddings in Qdrant.")

if __name__ == "__main__":
    main()