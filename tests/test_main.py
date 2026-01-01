import unittest
from unittest.mock import patch, mock_open, MagicMock
import os
import sys
import tempfile
import shutil

# Add the backend directory to the Python path to import main.py
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../backend')))

from main import get_all_file_paths, extract_text_from_file, chunk_text, embed, save_chunk_to_qdrant, create_collection, COHERE_EMBEDDING_DIMENSION, main

class TestPipeline(unittest.TestCase):

    @patch('main.os.walk')
    def test_get_all_file_paths(self, mock_os_walk):
        # Mocking a directory structure
        mock_os_walk.return_value = [
            ('/path/to/docs', ('subdir1', 'subdir2'), ('file1.md', 'file2.txt', 'image.png')),
            ('/path/to/docs/subdir1', (), ('file3.mdx', 'notes.txt')),
            ('/path/to/docs/subdir2', (), ('data.csv', 'report.pdf'))
        ]
        
        base_dir = '/path/to/docs'
        expected_paths = [
            os.path.join(base_dir, 'file1.md'),
            os.path.join(base_dir, 'file2.txt'),
            os.path.join(base_dir, 'subdir1', 'file3.mdx'),
            os.path.join(base_dir, 'subdir1', 'notes.txt')
        ]
        
        actual_paths = get_all_file_paths(base_dir)
        # Sort both lists for consistent comparison
        self.assertEqual(sorted(actual_paths), sorted(expected_paths))

    @patch('main.os.walk')
    def test_get_all_file_paths_empty(self, mock_os_walk):
        mock_os_walk.return_value = []
        base_dir = '/path/to/empty_docs'
        expected_paths = []
        actual_paths = get_all_file_paths(base_dir)
        self.assertEqual(actual_paths, expected_paths)

    @patch('main.os.walk')
    def test_get_all_file_paths_no_matching_files(self, mock_os_walk):
        mock_os_walk.return_value = [
            ('/path/to/docs', ('subdir1',), ('image.png', 'data.csv')),
        ]
        base_dir = '/path/to/docs'
        expected_paths = []
        actual_paths = get_all_file_paths(base_dir)
        self.assertEqual(actual_paths, expected_paths)

    @patch("builtins.open", new_callable=mock_open)
    def test_extract_text_from_file_markdown_with_frontmatter(self, mock_file):
        mock_file.return_value.__enter__.return_value.read.return_value = """---\ntitle: Test Title
description: Some description
---\n# Hello World
This is some content.
"""
        file_path = "/path/to/doc.md"
        expected_content = "# Hello World\nThis is some content."
        actual_content = extract_text_from_file(file_path)
        self.assertEqual(actual_content.strip(), expected_content.strip())

    @patch("builtins.open", new_callable=mock_open)
    def test_extract_text_from_file_markdown_no_frontmatter(self, mock_file):
        mock_file.return_value.__enter__.return_value.read.return_value = "# Hello World\nThis is some content."
        file_path = "/path/to/doc.md"
        expected_content = "# Hello World\nThis is some content."
        actual_content = extract_text_from_file(file_path)
        self.assertEqual(actual_content.strip(), expected_content.strip())

    @patch("builtins.open", new_callable=mock_open)
    def test_extract_text_from_file_text_file(self, mock_file):
        mock_file.return_value.__enter__.return_value.read.return_value = "Just plain text here.\nNo frontmatter."
        file_path = "/path/to/doc.txt"
        expected_content = "Just plain text here.\nNo frontmatter."
        actual_content = extract_text_from_file(file_path)
        self.assertEqual(actual_content.strip(), expected_content.strip())

    @patch("builtins.open", new_callable=mock_open)
    def test_extract_text_from_file_empty_file(self, mock_file):
        mock_file.return_value.__enter__.return_value.read.return_value = ""
        file_path = "/path/to/empty.md"
        expected_content = ""
        actual_content = extract_text_from_file(file_path)
        self.assertEqual(actual_content.strip(), expected_content.strip())

    @patch("builtins.open", side_effect=IOError("File not found"))
    def test_extract_text_from_file_error_handling(self, mock_file):
        file_path = "/path/to/nonexistent.md"
        # Expect an empty string or an appropriate error indicator
        actual_content = extract_text_from_file(file_path)
        self.assertEqual(actual_content, "")

    def test_chunk_text_empty(self):
        text = ""
        chunks = chunk_text(text)
        self.assertEqual(chunks, [])

    def test_chunk_text_single_paragraph(self):
        text = "This is a single paragraph."
        chunks = chunk_text(text, chunk_size=50)
        self.assertEqual(chunks, ["This is a single paragraph."])

    def test_chunk_text_multiple_paragraphs(self):
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        chunks = chunk_text(text, chunk_size=50)
        self.assertEqual(chunks, ["First paragraph.", "Second paragraph.", "Third paragraph."])

    def test_chunk_text_oversized_chunk(self):
        long_text = "A" * 600
        chunks = chunk_text(long_text, chunk_size=500, chunk_overlap=0)
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0], "A" * 500)
        self.assertEqual(chunks[1], "A" * 100)

    def test_chunk_text_with_overlap_oversized_paragraph(self):
        # Test case where a single paragraph is oversized and gets split with overlap
        long_paragraph = "The quick brown fox jumps over the lazy dog. " * 50 # ~2000 chars
        chunks = chunk_text(long_paragraph, chunk_size=500, chunk_overlap=100)
        self.assertGreater(len(chunks), 1) # Should be split into multiple chunks
        for i in range(len(chunks) - 1):
            # Check if there's overlap in the generated sub-chunks
            # This is a conceptual check; precise overlap depends on implementation
            self.assertTrue(chunks[i][-chunk_overlap:] in chunks[i+1] or chunks[i+1][:chunk_overlap] in chunks[i])
        
    def test_chunk_text_mixed_lengths(self):
        text = "Short one.\n\n" + ("Medium " * 10 + ".\n\n") + ("Long " * 100 + ".")
        chunks = chunk_text(text, chunk_size=50, chunk_overlap=0)
        
        self.assertEqual(chunks[0], "Short one.")
        
        # The medium chunk "Medium " * 10 + "." is 71 characters, which is > 50,
        # so it will be split into two chunks: 50 chars and 21 chars.
        self.assertEqual(chunks[1], ("Medium " * 7).strip() + " Medium .")
        self.assertEqual(chunks[2], "Medium " * 3 + ".")
        
        # The long chunk "Long " * 100 + "." is 501 characters, which is > 50,
        # so it will be split into multiple chunks. The first will be 50 chars.
        self.assertEqual(len(chunks[3]), 50)
        
    @patch('cohere.Client')
    @patch('main.COHERE_API_KEY', 'test_api_key')
    def test_embed_success(self, mock_cohere_client):
        mock_client_instance = MagicMock()
        mock_cohere_client.return_value = mock_client_instance
        
        mock_response = MagicMock()
        mock_response.embeddings = [[0.1, 0.2], [0.3, 0.4]]
        mock_client_instance.embed.return_value = mock_response

        text_chunks = ["chunk1", "chunk2"]
        embeddings = embed(text_chunks)
        
        self.assertEqual(embeddings, [[0.1, 0.2], [0.3, 0.4]])
        mock_cohere_client.assert_called_once_with('test_api_key')
        mock_client_instance.embed.assert_called_once_with(
            texts=text_chunks,
            model='embed-english-v3.0',
            input_type="classification"
        )

    @patch('cohere.Client', side_effect=Exception("API Error"))
    @patch('main.COHERE_API_KEY', 'test_api_key')
    def test_embed_api_error(self, mock_cohere_client):
        text_chunks = ["chunk1"]
        embeddings = embed(text_chunks)
        self.assertEqual(embeddings, [])

    @patch('main.COHERE_API_KEY', None)
    def test_embed_no_api_key(self):
        text_chunks = ["chunk1"]
        embeddings = embed(text_chunks)
        self.assertEqual(embeddings, [])

    @patch('main.QdrantClient')
    def test_save_chunk_to_qdrant_success(self, mock_qdrant_client):
        mock_client_instance = MagicMock()
        mock_qdrant_client.return_value = mock_client_instance
        
        collection_name = "test_collection"
        text_chunk = "test chunk"
        embedding = [0.1, 0.2, 0.3]
        metadata = {"source": "test_file.md", "chunk_number": 0}
        
        save_chunk_to_qdrant(mock_client_instance, collection_name, text_chunk, embedding, metadata)
        
        mock_client_instance.upsert.assert_called_once()
        args, kwargs = mock_client_instance.upsert.call_args
        self.assertEqual(kwargs['collection_name'], collection_name)
        points = kwargs['points']
        self.assertEqual(len(points), 1)
        self.assertIsInstance(points[0].id, str)
        self.assertEqual(points[0].vector, embedding)
        self.assertEqual(points[0].payload, {"text": text_chunk, **metadata})

    @patch('main.QdrantClient')
    def test_save_chunk_to_qdrant_error(self, mock_qdrant_client):
        mock_client_instance = MagicMock()
        mock_qdrant_client.return_value = mock_client_instance
        mock_client_instance.upsert.side_effect = Exception("Qdrant Error")
        
        collection_name = "test_collection"
        text_chunk = "test chunk"
        embedding = [0.1, 0.2, 0.3]
        metadata = {"source": "test_file.md", "chunk_number": 0}
        
        save_chunk_to_qdrant(mock_client_instance, collection_name, text_chunk, embedding, metadata)
        
        mock_client_instance.upsert.assert_called_once() # Still called once, but raised exception
        
    @patch('main.create_collection')
    @patch('main.get_all_file_paths')
    @patch('main.extract_text_from_file')
    @patch('main.chunk_text')
    @patch('main.embed')
    @patch('main.save_chunk_to_qdrant')
    @patch('main.QdrantClient')
    def test_main_function_success(self, mock_qdrant_client_cls, mock_save_chunk, mock_embed, mock_chunk_text, mock_extract_text, mock_get_file_paths, mock_create_collection):
        mock_qdrant_instance = MagicMock()
        mock_qdrant_client_cls.return_value = mock_qdrant_instance

        # Mock get_all_file_paths to return dummy files
        mock_get_file_paths.return_value = [
            os.path.join(tempfile.gettempdir(), "test_docs", "doc1.md"),
            os.path.join(tempfile.gettempdir(), "test_docs", "doc2.txt")
        ]

        # Mock extract_text_from_file
        mock_extract_text.side_effect = ["content of doc1", "content of doc2"]

        # Mock chunk_text
        mock_chunk_text.side_effect = [["chunk1.1", "chunk1.2"], ["chunk2.1"]]

        # Mock embed
        mock_embed.side_effect = [[[0.1, 0.1], [0.2, 0.2]], [[0.3, 0.3]]]

        # Call the main function
        main()

        # Assertions
        mock_create_collection.assert_called_once_with(mock_qdrant_instance, "rag_embedding")
        mock_get_file_paths.assert_called_once()
        self.assertEqual(mock_extract_text.call_count, 2)
        self.assertEqual(mock_chunk_text.call_count, 2)
        self.assertEqual(mock_embed.call_count, 2)
        self.assertEqual(mock_save_chunk.call_count, 3) # Total chunks: 2 + 1 = 3

        # Verify calls to save_chunk_to_qdrant
        mock_save_chunk.assert_any_call(mock_qdrant_instance, "rag_embedding", "chunk1.1", [0.1, 0.1], {"source": os.path.join(tempfile.gettempdir(), "test_docs", "doc1.md"), "chunk_number": 0})
        mock_save_chunk.assert_any_call(mock_qdrant_instance, "rag_embedding", "chunk1.2", [0.2, 0.2], {"source": os.path.join(tempfile.gettempdir(), "test_docs", "doc1.md"), "chunk_number": 1})
        mock_save_chunk.assert_any_call(mock_qdrant_instance, "rag_embedding", "chunk2.1", [0.3, 0.3], {"source": os.path.join(tempfile.gettempdir(), "test_docs", "doc2.txt"), "chunk_number": 0})
