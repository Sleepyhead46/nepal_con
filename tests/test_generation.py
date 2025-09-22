import unittest
from src.answer_generation.response_generator import ResponseGenerator

class TestResponseGenerator(unittest.TestCase):

    def setUp(self):
        self.response_generator = ResponseGenerator()

    def test_generate_response(self):
        query = "What is the capital of Nepal?"
        expected_response = "The capital of Nepal is Kathmandu."
        actual_response = self.response_generator.generate_response(query)
        self.assertEqual(actual_response, expected_response)

    def test_generate_response_with_no_query(self):
        query = ""
        expected_response = "No query provided."
        actual_response = self.response_generator.generate_response(query)
        self.assertEqual(actual_response, expected_response)

    def test_generate_response_with_invalid_query(self):
        query = "Invalid query?"
        expected_response = "I'm sorry, I cannot process that query."
        actual_response = self.response_generator.generate_response(query)
        self.assertEqual(actual_response, expected_response)

if __name__ == '__main__':
    unittest.main()