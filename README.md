# AskMyDocs

**AskMyDocs is a Dockerized Retrieval-Augmented Generation (RAG) application. Upload PDF documents, ask questions in natural language, and get answers grounded in the documents, with the source pages shown.**

Instead of searching through long documents by hand, you ask a question and get a context-grounded answer with references to the pages it came from.

The pipeline combines dense semantic search, BM25 keyword retrieval, Reciprocal Rank Fusion (RRF) and cross-encoder reranking to find the right passages. Answers are generated using the Groq API with the `openai/gpt-oss-120b` model.

**Demo video:** [Watch the 2-minute walkthrough](https://youtu.be/zDpx72gRv-c)

## Key Features

- **PDF processing:** Extracts text and page numbers from uploaded PDFs.
- **Chunking:** Splits text into overlapping chunks aligned to sentence and paragraph boundaries, keeping page references.
- **Hybrid retrieval:** Dense vector search (Sentence Transformers + ChromaDB) and BM25, fused with RRF.
- **Cross-encoder reranking:** Reorders the fused candidates to put the best evidence first.
- **LLM:** Groq API with `openai/gpt-oss-120b` generates answers grounded in the retrieved document context.
- **Source references:** Shows the pages and supporting text behind each answer.
- **Unanswerable question handling:** Returns a fallback answer when the documents do not contain the information.
- **Document management:** Upload, replace and delete indexed PDFs.
- **Dockerized setup:** React frontend and FastAPI backend run with Docker Compose.
- **Evaluation pipeline:** A 30-question development set, a 24-question held-out test set on a different document, and a reranking benchmark.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 19, Vite |
| Backend | Python 3.12, FastAPI, Uvicorn |
| PDF processing | PyMuPDF |
| Embedding model | paraphrase-multilingual-MiniLM-L12-v2 (Sentence Transformers) |
| Vector database | ChromaDB |
| Keyword search | BM25 |
| Retrieval fusion | Reciprocal Rank Fusion |
| Reranker | BAAI/bge-reranker-v2-m3 |
| LLM | Groq API (`openai/gpt-oss-120b`) |
| Web server | Nginx |
| Containers | Docker, Docker Compose |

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

    CTX --> LLM[Groq API - GPT OSS 120B]
    Q --> LLM

    LLM --> ANS[Grounded Answer]
    CTX --> SRC[Source References]

    ANS --> FE
    SRC --> FE
```

## Screenshots

### Home Screen

![AskMyDocs Home Screen](frontend-react/screenshots/home.png)

### Chat with Source Citations

![Chat Response with Sources](frontend-react/screenshots/chat-response.png)

### Document Deletion Confirmation

![Document Deletion Confirmation](frontend-react/screenshots/delete-confirmation.png)

## Running the Project

### Prerequisites

- Docker Desktop with Docker Compose.
- A [Groq API key](https://console.groq.com/keys).
- Git.
- An internet connection for the first Hugging Face model downloads.

**Platform note:** The backend image installs CPU-only PyTorch. It has been built and tested on Apple Silicon (ARM64). Other architectures have not been verified.

### 1. Clone the repository

```bash
git clone https://github.com/kartik666sahu-collab/askmydocs.git
cd askmydocs
```

### 2. Configure the Groq API

Create your environment file:

```bash
cp .env.example .env
```

Open `.env` and add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Get an API key from [Groq Console](https://console.groq.com/keys).

Keep `.env` private. Never commit your API key to Git.

### 3. Start with Docker Compose

```bash
docker compose up --build -d
```

The first build can take several minutes while dependencies and models download. Hugging Face models are cached in a Docker volume, so later starts are faster.

### 4. Open the app

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Health check | http://localhost:8000/health (returns `{"status":"ok"}`) |

Useful commands:

```bash
docker compose ps              # container status
docker compose logs -f api     # backend logs
docker compose down            # stop everything
```

### 5. Use it

1. Open the frontend and upload a PDF.
2. Wait for processing and indexing to finish.
3. Ask a question about the document.
4. Read the answer and its source references.

Uploaded files and the ChromaDB data persist in the Docker volume mounted at `./data`.

## Configuration

Settings come from a `.env` file in the project root.

| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | Required | Groq API authentication key |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Groq model used for answer generation |
| `MAX_UPLOAD_MB` | `50` | Maximum PDF upload size |
| `CORS_ORIGINS` | Local frontend origins | Allowed frontend origins |
| `VITE_API_URL` | `http://127.0.0.1:8000` | Backend URL used by the frontend |

Example configuration:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
MAX_UPLOAD_MB=50
VITE_API_URL=http://127.0.0.1:8000
```

`VITE_API_URL` is injected when the frontend image is built. If you change it, rebuild the frontend image.

## Project Structure

```text
askmydocs/
├── backend/
│   ├── chunker.py
│   ├── document_processor.py
│   ├── embeddings.py
│   ├── keyword_search.py
│   ├── llm.py
│   ├── main.py              # retrieval + answer pipeline
│   ├── pdf_processor.py
│   ├── reranker.py
│   ├── vector_store.py
│   └── benchmark_reranking.py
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
├── api.py                   # FastAPI app
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

Runtime files such as uploaded PDFs and the ChromaDB database live under `data/` and are not tracked in Git.

## Tests

Install development dependencies and run the automated test suite (36 tests):

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests/
```

## Evaluation

AskMyDocs was evaluated on two datasets:

- **Development set:** 30 questions on the PMJVK government guidelines PDF. It was used while building the pipeline.
- **Held-out test set:** 24 questions on a separate Cloud Computing PDF. The retrieval and reranking configuration was not changed for this evaluation.

Every number below is retrieval-only. It shows whether the right evidence reached the top of the ranking, not whether the final generated answer was correct.

### Metric definitions

- **Evidence phrase recall:** Share of manually defined evidence phrases found collectively in the top 5 chunks.
- **Complete evidence by k:** Share of questions for which all evidence phrases appear collectively in the first k ranked chunks.
- **MRR (Mean Reciprocal Rank):** The average reciprocal of the rank at which complete evidence is first reached across the ranked chunks. Questions without complete evidence in the top 30 receive a reciprocal rank of zero.

### Method

1. Retrieve the top 30 candidates with dense search and BM25.
2. Fuse them with Reciprocal Rank Fusion (RRF).
3. **Before reranking:** use the RRF order.
4. **After reranking:** apply the cross-encoder (`BAAI/bge-reranker-v2-m3`) to the same 30 candidates.
5. Compare evidence phrase recall (top 5) and complete evidence by k = 1, 3, 5, 10.

Both settings use the same candidate pool, so the comparison measures the effect of changing the candidate order through cross-encoder reranking.

Reproduce:

```bash
python -m backend.benchmark_reranking --split dev
python -m backend.benchmark_reranking --split test
```

### Development results (PMJVK, 28 answerable questions)

| Metric | Before reranking | After reranking |
|---|---:|---:|
| Evidence phrases retrieved | 75/96 | 96/96 |
| Evidence phrase recall | 78.12% | 100.00% |
| Complete evidence by k=1 | 50.00% (14/28) | 85.71% (24/28) |
| Complete evidence by k=3 | 67.86% (19/28) | 100.00% (28/28) |
| Complete evidence by k=5 | 82.14% (23/28) | 100.00% (28/28) |
| Complete evidence by k=10 | 92.86% (26/28) | 100.00% (28/28) |
| MRR | 0.6287 | 0.9167 |

Reranking improved evidence phrase recall by 21.88 percentage points and complete evidence at k=5 by 17.86 points. These are development results and are not an unbiased estimate of performance.

The benchmark was run against a shared vector collection containing both PMJVK and Cloud Computing documents (727 chunks in total). Cross-document competition may affect the pre-reranking candidate set and could explain differences from earlier development runs. Its exact contribution has not been isolated experimentally.

The 30-question development set also includes 2 unanswerable questions. End-to-end results on the full set: exact keyword coverage 100% (30/30) and LLM-judge evaluation 100% (30/30).

Reproduce the end-to-end evaluation:

```bash
python -m backend.evaluate_pipeline
```

The evaluation judge uses the Groq API. Its results depend on model behavior and API availability, so treat them as a rough check rather than a rigorous measure.

### Held-out results (Cloud Computing, 24 questions)

The test set has 13 factual questions, 11 multi-point questions and 106 manually defined evidence phrases.

| Metric | Before reranking | After reranking |
|---|---:|---:|
| Evidence phrases retrieved | 83/106 | 93/106 |
| Evidence phrase recall | 78.30% | 87.74% |
| Complete evidence by k=1 | 16.67% (4/24) | 16.67% (4/24) |
| Complete evidence by k=3 | 50.00% (12/24) | 66.67% (16/24) |
| Complete evidence by k=5 | 58.33% (14/24) | 75.00% (18/24) |
| Complete evidence by k=10 | 75.00% (18/24) | 83.33% (20/24) |
| MRR | 0.3437 | 0.4254 |

On the held-out Cloud Computing document, reranking raised complete evidence at k=5 from 58.3% to 75.0% and MRR from 0.344 to 0.425.

Performance is lower than on the development set (75% vs 100% at k=5), which is the expected gap when a pipeline was tuned on one document.

Reranking did not help at k=1 on this set. Multi-point questions (11 of 24) often require evidence from multiple chunks, which limits complete-evidence coverage at k=1. Use k=3 and k=5 to compare.

### Error analysis

The first held-out run flagged seven questions without complete evidence in the top five reranked chunks. One of them (Q21) was a labelling error: its evidence phrase did not match the PDF wording and was corrected. Six genuine failures remain:

| Failure category | Questions | Count |
|---|---|---:|
| Ranking failure | Q3, Q4 | 2 |
| Retrieval/candidate-generation or chunking failure | Q1, Q2, Q5, Q11 | 4 |

- **Ranking failures (Q3, Q4):** All evidence was inside the top 30 candidates, but complete evidence was only reached at reranked ranks 6 and 7.
- **Retrieval or chunking failures (Q1, Q2, Q5, Q11):** The evidence phrases exist in the extracted PDF text but are missing from the top 30 candidates. These four cap the maximum complete-evidence coverage at 20/24 (83.3%) under the current top-30 candidate pool, regardless of reranking.

No retrieval or reranking settings were changed based on this analysis. The held-out results therefore measure the unchanged retrieval pipeline, with the Q21 evidence phrase corrected to match the source document. Separating candidate-generation limits from chunk-boundary effects for the four retrieval cases is future work.

### Evaluation limitations

- Evidence phrase matching is exact after lowercasing and whitespace normalization. It is not a semantic relevance metric.
- Evidence phrases were written by hand from the source documents. One held-out phrase was corrected after inspecting the original PDF wording (Q21).
- The held-out set covers one additional document and 24 questions. It does not establish generalization across all document types.
- These metrics measure evidence coverage and ranking, not final answer accuracy. Generated answers were evaluated only on the development set.
- Development results should always be read separately from held-out results.

## Known Limitations and Future Work

- **Four held-out questions are unreachable** because the evidence never enters the top 30 candidates. Investigating chunk size, overlap and candidate pool size is the next step, ideally measured on a new third-document test set.
- **Generated-answer accuracy** has not been measured on unseen documents.
- **Groq API dependency:** Answer generation requires an internet connection and a valid Groq API key. API rate limits and availability apply.
- **Scanned PDFs** are not supported (no OCR).
- Docker builds are verified on Apple Silicon only.
- No authentication or multi-user document management.
