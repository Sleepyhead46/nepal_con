import unittest
from src.query_pipeline.cache_lookup import CacheLookup
from src.query_pipeline.kb_lookup import KbLookup
from src.query_pipeline.db_query import DbQuery
from src.query_pipeline.llm_processor import LlmProcessor

class TestQueryPipeline(unittest.TestCase):

    def setUp(self):
        self.cache_lookup = CacheLookup()
        self.kb_lookup = KbLookup()
        self.db_query = DbQuery()
        self.llm_processor = LlmProcessor()

    def test_cache_lookup(self):
        # Test cache lookup functionality
        result = self.cache_lookup.check_cache("test_key")
        self.assertIsInstance(result, bool)

    def test_kb_lookup(self):
        # Test knowledge base lookup functionality
        result = self.kb_lookup.query("test_query")
        self.assertIsNotNone(result)

    def test_db_query(self):
        # Test database query functionality
        result = self.db_query.query("SELECT * FROM test_table")
        self.assertIsInstance(result, list)

    def test_llm_processing(self):
        # Test language model processing functionality
        response = self.llm_processor.process_query("What is the capital of Nepal?")
        self.assertIn("Kathmandu", response)

if __name__ == '__main__':
    unittest.main()