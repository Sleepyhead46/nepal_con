# rag-system

## Overview
The rag-system is a document processing application designed to ingest, process, and generate responses based on various document types, particularly PDFs. The system utilizes embeddings and a query pipeline to efficiently retrieve and generate information.

## Project Structure
```
rag-system
├── src
│   ├── document_ingestion
│   ├── embeddings
│   ├── query_pipeline
│   ├── answer_generation
│   ├── caching
│   └── app.py
├── data
│   └── documents
├── config
├── tests
├── requirements.txt
├── .env.example
├── docker-compose.yml
└── README.md
```

## Installation
1. Clone the repository:
   ```
   git clone <repository-url>
   cd rag-system
   ```

2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install the required packages:
   ```
   pip install -r requirements.txt
   ```

## Usage
1. Place your documents in the `data/documents` directory.
2. Configure your settings in `config/settings.py`.
3. Run the application:
   ```
   python src/app.py
   ```

## Testing
To run the tests, use:
```
pytest tests/
```

## Docker
To run the application using Docker, use:
```
docker-compose up
```

## Contributing
Contributions are welcome! Please submit a pull request or open an issue for discussion.

## License
This project is licensed under the MIT License. See the LICENSE file for details.