# AskMyDocs

**AskMyDocs is a Dockerized Retrieval-Augmented Generation (RAG) application that allows users to upload PDF documents and ask questions about their contents using natural language.**

Instead of manually searching through lengthy documents, users can ask questions and receive context-grounded answers with references to relevant source pages.

The application combines semantic search, BM25 keyword retrieval, Reciprocal Rank Fusion (RRF), and cross-encoder reranking to improve the retrieval of relevant document passages. Answer generation is handled locally using Qwen 2.5 3B through Ollama.

## Key Features

- **PDF Processing:** Extracts text and page information from uploaded PDF documents.
- **Intelligent Chunking:** Splits document content into manageable, overlapping chunks while preserving page references.
- **Semantic Search:** Uses Sentence Transformers embeddings to retrieve relevant document content.
- **Hybrid Retrieval:** Combines dense vector search and BM25 keyword search using Reciprocal Rank Fusion.
- **Cross-Encoder Reranking:** Reorders retrieved passages to improve evidence relevance.
- **Local LLM:** Uses Qwen 2.5 3B through Ollama to generate answers from retrieved context.
- **Source References:** Displays relevant document pages and supporting text.
- **Unanswerable Question Handling:** Returns a fallback response when the required information cannot be found in the provided documents.
- **Document Management:** Supports uploading and replacing indexed PDF documents.
- **Dockerized Deployment:** Runs the React frontend and FastAPI backend using Docker Compose.
- **Evaluation Pipeline:** Includes a 30-question evaluation dataset and a reranking benchmark.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19 |
| Frontend Build Tool | Vite |
| Backend | Python 3.12, FastAPI |
| API Server | Uvicorn |
| PDF Processing | PyMuPDF |
| Embeddings | Sentence Transformers |
| Embedding Model | paraphrase-multilingual-MiniLM-L12-v2 |
| Vector Database | ChromaDB |
| Keyword Search | BM25 |
| Retrieval Fusion | Reciprocal Rank Fusion |
| Reranking | BAAI/bge-reranker-v2-m3 |
| Local LLM | Qwen 2.5 3B |
| LLM Runtime | Ollama |
| Web Server | Nginx |
| Containerization | Docker and Docker Compose |

## System Architecture

```mermaid
flowchart TD
    U[User] --> FE[React Frontend]

    FE -->|PDF Upload| API[FastAPI Backend]
    API --> PDF[PyMuPDF Text Extraction]
    PDF --> CH[Text Chunking]
    CH --> EMB[Embedding Generation]
    EMB --> DB[(ChromaDB)]
    CH --> BM[BM25 Index]

    FE -->|Question| API
    API --> Q[Query Processing]

    Q --> QE[Query Embedding]
    QE --> DS[Dense Vector Search]
    DB --> DS

    Q --> KS[BM25 Keyword Search]
    BM --> KS

    DS --> RRF[Reciprocal Rank Fusion]
    KS --> RRF

    RRF --> CE[Cross-Encoder Reranking]
    CE --> CTX[Selected Context Chunks]

    CTX --> LLM[Qwen 2.5 3B via Ollama]
    Q --> LLM

    LLM --> ANS[Grounded Answer]
    CTX --> SRC[Source References]

    ANS --> FE
    SRC --> FE
```

## Project Structure

```text
askmydocs/
├── backend/
│   ├── chunker.py
│   ├── document_processor.py
│   ├── embeddings.py
│   ├── keyword_search.py
│   ├── llm.py
│   ├── main.py
│   ├── pdf_processor.py
│   ├── reranker.py
│   ├── retrieval.py
│   └── vector_store.py
├── frontend-react/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatSection.jsx
│   │   │   └── DocumentUpload.jsx
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── main.jsx
│   ├── Dockerfile
│   └── nginx.conf
├── tests/
│   ├── test_api_workflow.py
│   └── test_pipeline_units.py
├── data/
│   └── evaluation_questions.json
├── api.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

**Note:** Runtime files such as uploaded PDFs and the ChromaDB database are stored under `data/` and are not tracked in Git.

## Prerequisites

Before running AskMyDocs, make sure you have:

- Docker Desktop with Docker Compose.
- [Ollama](https://ollama.com/download) installed and running.
- Git installed.
- An internet connection for the initial Hugging Face model downloads.

**Platform note:** The backend Dockerfile installs CPU-only PyTorch from the official PyTorch package index. The Docker image has been successfully built and tested on Apple Silicon (ARM64). Support for other architectures has not yet been verified.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/kartik666sahu-collab/askmydocs.git
cd askmydocs
```

### 2. Download the Local LLM

Pull the Qwen 2.5 3B model:

```bash
ollama pull qwen2.5:3b
```

Make sure Ollama is running before starting the application.

### 3. Start AskMyDocs Using Docker Compose

Build the images and start both services:

```bash
docker compose up --build -d
```

The first build and startup may take several minutes because dependencies and machine-learning models need to be installed or downloaded. Hugging Face models are stored in a persistent Docker volume, so subsequent container starts can reuse the cached models.

### 4. Access the Application

Once the containers are running, open:

**Frontend:**
```text
http://localhost:5173
```

**Backend API:**
```text
http://localhost:8000
```

**API Health Check:**
```text
http://localhost:8000/health
```

The health endpoint should return:

```json
{"status":"ok"}
```

Check container status:

```bash
docker compose ps
```

View backend logs:

```bash
docker compose logs -f api
```

Stop the application:

```bash
docker compose down
```

### 5. Use the Application

1. Open the AskMyDocs frontend.
2. Upload a PDF document.
3. Wait for document processing and indexing to complete.
4. Enter a question about the uploaded document.
5. Review the generated answer and its supporting source references.

Uploaded documents and ChromaDB data are persisted through the Docker volume mounted at `./data`.

## Configuration

The application supports environment-based configuration through a `.env` file in the project root.

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_URL` | `http://host.docker.internal:11434/api/generate` | Ollama API endpoint |
| `OLLAMA_MODEL` | `qwen2.5:3b` | LLM model |
| `MAX_UPLOAD_MB` | `50` | Maximum PDF upload size |
| `CORS_ORIGINS` | Local frontend origins | Allowed frontend origins |
| `VITE_API_URL` | `http://127.0.0.1:8000` | Backend URL used by the frontend |

Example `.env`:

```env
OLLAMA_URL=http://host.docker.internal:11434/api/generate
OLLAMA_MODEL=qwen2.5:3b
MAX_UPLOAD_MB=50
VITE_API_URL=http://127.0.0.1:8000
```

**Note:** `VITE_API_URL` is injected during the frontend Docker build. If you change it, rebuild the frontend image.

## Evaluation Results

AskMyDocs was evaluated using a test dataset of 30 questions based on the PMJVK government guidelines PDF.

### Evaluation Metrics

| Metric | Result |
|---|---:|
| Total questions evaluated | 30 |
| Exact keyword coverage | 100% (30/30) |
| Retrieval recall (answerable questions) | 100% (28/28) |
| LLM-based evaluation | 100% (30/30) |

### What These Metrics Mean

- **Exact keyword coverage:** Measures whether generated answers contain the expected keywords.
- **Retrieval recall:** Measures whether retrieved document chunks contain the expected evidence keywords for answerable questions.
- **LLM-based evaluation:** Uses a locally running LLM judge to compare generated answers with expected answers for semantic correctness.

### Test Dataset

The evaluation dataset contains:

- 22 factual questions.
- 6 multi-point questions.
- 2 unanswerable questions.

In total, 28 questions are answerable from the document, while 2 test whether the system correctly handles unavailable information.

### Reranking Benchmark

To measure the impact of cross-encoder reranking, a benchmark was conducted using the 28 answerable questions from the evaluation dataset.

#### Benchmark Methodology

1. Retrieve the top 30 candidates using dense vector search and BM25 keyword search.
2. Combine both result sets using Reciprocal Rank Fusion (RRF).
3. **Before reranking:** Evaluate the top 5 RRF candidates.
4. **After reranking:** Apply the cross-encoder (`BAAI/bge-reranker-v2-m3`) to the same 30 candidates and evaluate its top 5 results.
5. Measure how many manually defined evidence phrases appear in the selected chunks.

Both comparisons use the same candidate pool to isolate the contribution of cross-encoder reranking.

#### Results

| Metric | Before Reranking | After Reranking |
|---|---:|---:|
| Evidence phrases retrieved | 77/96 | 96/96 |
| Evidence phrase recall | 80.21% | 100.00% |
| Questions with complete evidence | 24/28 | 28/28 |
| Complete evidence recall | 85.71% | 100.00% |

#### Interpretation

Cross-encoder reranking improved:

- Evidence phrase recall by **19.79 percentage points**.
- Complete evidence recall by **14.29 percentage points**.

All 28 answerable questions had their configured evidence phrases represented in the top 5 reranked chunks.

#### Evaluation Limitations

- Evidence phrase recall uses exact keyword/phrase matching after whitespace normalization. It is not a semantic relevance metric.
- Evidence phrases were manually defined using the source document.
- The benchmark evaluates one government guidelines PDF and 28 answerable questions.
- Results do not guarantee equivalent performance on unseen questions or documents.
- The benchmark measures retrieval evidence coverage, not final answer accuracy.

## Screenshots

### Home Screen
![AskMyDocs Home Screen](frontend-react/screenshots/home.png)

### Chat with Source Citations
![Chat Response with Sources](frontend-react/screenshots/chat-response.png)

### Document Deletion Confirmation
![Document Deletion Confirmation](frontend-react/screenshots/delete-confirmation.png)

### Automated Tests

The automated test suite currently passes **36 tests**.

```bash
pytest -q
```

## Limitations and Future Improvements

- Verify Docker build compatibility across x86-64 and other architectures.
- Expand the evaluation dataset across more document types and domains.
- Improve evaluation using additional semantic retrieval metrics.
- Explore authentication and multi-user document management.
- Improve deployment and monitoring for production environments.

## Project Status

AskMyDocs currently provides a working end-to-end workflow with:

- React frontend.
- FastAPI backend.
- Hybrid retrieval and cross-encoder reranking.
- Local LLM answer generation.
- PDF upload and document indexing.
- Source references.
- Automated evaluation and tests.
- Docker Compose setup.

## Evaluation Note

These results represent performance on the current 30-question test dataset. They do not guarantee 100% accuracy on unseen questions or documents. Keyword-based retrieval evaluation and automated LLM judging have limitations, so further manual validation is necessary.
