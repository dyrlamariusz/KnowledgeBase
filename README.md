# KnowledgeBase - Administrator

A demo application of a RAG (Retrieval-Augmented Generation) system with three search modes: TextRAG, FactRAG and GraphRAG.

## Project description

The system supports knowledge management through:

* Article management (source documents)
* Fact and entity management (structured knowledge)
* Knowledge graph management (relationships between entities)
* Information retrieval using three RAG policies
* Analysis of system data and metrics

## Project structure

```
├── backend/               # Backend code (FastAPI)
│   ├── app/              # Main application code
│   │   ├── api/         # API endpoints
│   │   ├── core/        # Configuration and settings
│   │   ├── db/          # Database models
│   │   ├── rag/         # RAG implementation
│   │   └── services/    # Business services
│   ├── tests/           # Tests
│   └── requirements.txt  # Python dependencies
└── frontend/             # Frontend code (React)
    ├── public/          # Static files
    ├── src/             # Source code
    │   ├── components/  # React components
    │   ├── pages/       # Application pages
    │   ├── services/    # API services
    │   └── utils/       # Helper utilities
    └── package.json     # npm dependencies
```

## Features

1. **Article management**
   * Adding, editing and deleting documents
   * Document indexing
   * Browsing chunks
2. **Fact and entity management**
   * Creating and editing facts
   * Managing entities and their aliases
   * Linking facts to source documents
3. **Knowledge graph**
   * Knowledge graph visualization
   * Creating and editing relationships between entities
   * Path finding in the graph
4. **Search (RAG)**
   * TextRAG: retrieval based on text chunks
   * FactRAG: retrieval based on facts
   * GraphRAG: retrieval based on the knowledge graph
   * AutoRAG: automatic policy selection (heuristics or an ML router)
5. **Data analysis**
   * Dashboard with key metrics
   * Query history
   * Answer quality metrics

## Technologies

* **Backend:** FastAPI (Python)
* **Frontend:** React, TypeScript
* **Databases:** PostgreSQL (relational), Qdrant (vector), Neo4j (graph)
* **RAG:** LangChain, vector embeddings (sentence-transformers)
* **UI:** Material-UI or a similar component library

## Running the local environment

1. Start the dependent services (PostgreSQL and Qdrant):

   ```
   docker-compose up -d
   ```

2. Set the environment variables (example in `.env`):

   ```
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/rag_system
   QDRANT_HOST=localhost
   QDRANT_PORT=6333
   ```

3. Install the backend dependencies and start the API:

   ```
   cd backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

4. Frontend:

   ```
   cd frontend
   npm install
   npm start
   ```

## ML router for RAG policy selection

By default, automatic policy selection uses heuristics. To use an ML model instead:

1. Collect training data: the `search_queries` table should contain the queries and a `policy` column with the policies that were actually used.
2. Train the model:

   ```
   python backend/eval/train_policy_router.py --out backend/models/policy_router.joblib
   ```

   (Use your own environment instead of `poetry run`. The `--min-per-class` parameter sets the minimum number of examples per class.)

3. Set the environment variables:

   ```
   POLICY_ROUTER_MODE=ml
   POLICY_ROUTER_MODEL_PATH=backend/models/policy_router.joblib
   ```

4. Restart the backend. If the model isn't available or an error occurs, the system automatically falls back to heuristics.
