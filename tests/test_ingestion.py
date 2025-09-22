import unittest
from src.document_ingestion.pdf_processor import PdfProcessor
from src.document_ingestion.text_chunker import TextChunker
from src.document_ingestion.metadata_extractor import MetadataExtractor

class TestDocumentIngestion(unittest.TestCase):

    def setUp(self):
        self.pdf_processor = PdfProcessor()
        self.text_chunker = TextChunker()
        self.metadata_extractor = MetadataExtractor()

    def test_pdf_processing(self):
        # Test PDF processing functionality
        pdf_path = 'path/to/sample.pdf'
        text = self.pdf_processor.extract_text(pdf_path)
        self.assertIsInstance(text, str)

    def test_text_chunking(self):
        # Test text chunking functionality
        text = "This is a sample text that needs to be chunked."
        chunks = self.text_chunker.chunk_text(text, chunk_size=10)
        self.assertGreater(len(chunks), 1)

    def test_metadata_extraction(self):
        # Test metadata extraction functionality
        pdf_path = 'path/to/sample.pdf'
        metadata = self.metadata_extractor.extract_metadata(pdf_path)
        self.assertIn('title', metadata)
        self.assertIn('author', metadata)

if __name__ == '__main__':
    unittest.main()