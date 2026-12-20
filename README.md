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
- **Evaluation Pipeline:** Includes a 30-question development dataset, a 24-question held-out test dataset, and a cross-encoder reranking benchmark.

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
│   ├── evaluation_questions.json
│   └── cloud_computing_test_questions.json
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

AskMyDocs was evaluated using two datasets:

- **Development dataset:** 30 questions based on the PMJVK government guidelines PDF.
- **Held-out test dataset:** 24 questions based on a separate Cloud Computing PDF.

The development dataset was used during pipeline development. The held-out test dataset was kept separate to evaluate retrieval and reranking on a different document domain.

### Development Evaluation — PMJVK

The development dataset contains 30 questions:

- 22 factual questions.
- 6 multi-point questions.
- 2 unanswerable questions.

| Metric | Result |
|---|---:|
| Total questions evaluated | 30 |
| Exact keyword coverage | 100% (30/30) |
| Retrieval recall (answerable questions) | 100% (28/28) |
| LLM-based evaluation | 100% (30/30) |

**Metric definitions:**

- **Exact keyword coverage:** Measures whether generated answers contain the expected keywords.
- **Retrieval recall:** Measures whether retrieved document chunks contain the expected evidence keywords for answerable questions.
- **LLM-based evaluation:** Uses a locally running LLM judge to compare generated answers with expected answers for semantic correctness.

### Development Reranking Benchmark

The reranking benchmark used the 28 answerable PMJVK questions.

#### Methodology

1. Retrieve the top 30 candidates using dense vector search and BM25 keyword search.
2. Combine both result sets using Reciprocal Rank Fusion (RRF).
3. Before reranking, evaluate the top 5 RRF candidates.
4. After reranking, apply the cross-encoder (`BAAI/bge-reranker-v2-m3`) to the same 30 candidates and evaluate its top 5 results.
5. Measure how many manually defined evidence phrases appear in the selected chunks.

#### Results

| Metric | Before Reranking | After Reranking |
|---|---:|---:|
| Evidence phrases retrieved | 77/96 | 96/96 |
| Evidence phrase recall | 80.21% | 100.00% |
| Questions with complete evidence | 24/28 | 28/28 |
| Complete evidence recall | 85.71% | 100.00% |

Cross-encoder reranking improved evidence phrase recall by **19.79 percentage points** and complete evidence recall by **14.29 percentage points**.

These are development results and should not be interpreted as unbiased test performance.

### Held-Out Evaluation — Cloud Computing

To evaluate generalization beyond the PMJVK document, a separate Cloud Computing PDF was indexed alongside the original government guidelines.

The held-out dataset contains 24 questions:

- 13 factual questions.
- 11 multi-point questions.
- 106 manually defined retrieval evidence phrases.

The retrieval and reranking configuration was kept unchanged for this evaluation.

#### Benchmark Methodology

1. Retrieve the top 30 candidates using dense vector search and BM25.
2. Fuse candidates using Reciprocal Rank Fusion (RRF).
3. Compare the top 5 RRF candidates against the top 5 cross-encoder-reranked candidates.
4. Calculate evidence phrase recall and complete evidence recall across the top 5 chunks.
5. Calculate Hit@K and Mean Reciprocal Rank (MRR) using a strict single-chunk relevance definition.

#### Results

| Metric | Before Reranking | After Reranking |
|---|---:|---:|
| Evidence phrases retrieved | 82/106 | 92/106 |
| Evidence phrase recall | 77.36% | 86.79% |
| Questions with complete evidence | 13/24 | 17/24 |
| Complete evidence recall | 54.17% | 70.83% |
| Hit@1 | 16.67% | 16.67% |
| Hit@3 | 20.83% | 25.00% |
| Hit@5 | 20.83% | 25.00% |
| MRR | 0.1875 | 0.2083 |

#### Interpretation

On the held-out Cloud Computing dataset, cross-encoder reranking improved:

- Evidence phrase recall by **9.43 percentage points**.
- Complete evidence recall by **16.66 percentage points**.
- Hit@5 by **4.17 percentage points**.
- MRR from **0.1875 to 0.2083**.

The results indicate that reranking improved evidence coverage on a second document domain, although ranking improvements were more modest.

#### Evaluation Metric Definitions

- **Evidence phrase recall:** Percentage of manually defined evidence phrases found across the selected top 5 chunks.
- **Complete evidence recall:** Percentage of questions for which all configured evidence phrases were found collectively across the top 5 chunks.
- **Hit@K:** Percentage of questions for which at least one of the first K individual chunks contains every configured evidence phrase.
- **MRR (Mean Reciprocal Rank):** Average reciprocal rank of the first individual chunk containing every configured evidence phrase. Questions without such a chunk in the 30 candidates receive a reciprocal rank of zero.

#### Evaluation Limitations

- Evidence phrase matching uses exact phrase matching after whitespace normalization. It is not a semantic relevance metric.
- Evidence phrases were manually defined using the source documents.
- Hit@K and MRR use a strict single-chunk relevance definition. They may not recognize relevant evidence distributed across multiple chunks.
- The held-out evaluation covers one additional document and 24 questions; it does not establish generalization across all document types.
- These retrieval metrics measure evidence coverage and ranking, not final answer accuracy.
- Development results must be distinguished from held-out test results when interpreting performance.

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

AskMyDocs was evaluated using a 30-question development dataset based on PMJVK guidelines and a separate 24-question held-out dataset based on a Cloud Computing document.

The results provide an initial assessment of retrieval and reranking performance across two document domains. They do not guarantee equivalent performance on unseen documents or questions. Evidence phrase matching is exact after whitespace normalization, and retrieval metrics do not measure final answer accuracy. Further evaluation across larger and more diverse datasets is necessary.
