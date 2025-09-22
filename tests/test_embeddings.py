import unittest
from src.embeddings.embedding_model import EmbeddingModel
from src.embeddings.vector_store import VectorStore

class TestEmbeddingModel(unittest.TestCase):

    def setUp(self):
        self.embedding_model = EmbeddingModel()
        self.vector_store = VectorStore()

    def test_generate_embeddings(self):
        text = "This is a test sentence."
        embeddings = self.embedding_model.generate_embeddings(text)
        self.assertIsNotNone(embeddings)
        self.assertEqual(len(embeddings), self.embedding_model.embedding_dimension)

    def test_add_and_query_vector_store(self):
        text = "Another test sentence."
        embeddings = self.embedding_model.generate_embeddings(text)
        self.vector_store.add_vector(embeddings)
        queried_vector = self.vector_store.query_vector(embeddings)
        self.assertEqual(queried_vector, embeddings)

if __name__ == '__main__':
    unittest.main()