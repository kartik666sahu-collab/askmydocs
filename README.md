# AskMyDocs

**AskMyDocs is a local Retrieval-Augmented Generation (RAG) application that lets users upload PDF documents and ask questions about their contents using natural language.**

Instead of manually searching through lengthy documents, users can ask questions and receive context-grounded answers with references to the relevant source pages.

## Key Features

- **PDF Processing:** Extracts text from uploaded PDF documents.
- **Intelligent Chunking:** Splits document content into manageable, overlapping chunks while preserving page information.
- **Semantic Search:** Uses sentence-transformer embeddings to retrieve relevant document content.
- **Hybrid Retrieval:** Combines dense vector search and BM25 keyword search using Reciprocal Rank Fusion (RRF).
- **Cross-Encoder Reranking:** Improves retrieval relevance by reranking candidate passages.
- **Local LLM:** Uses Qwen 2.5 3B through Ollama to generate answers from retrieved context.
- **Source References:** Displays relevant document pages and retrieved text chunks.
- **Evaluation Pipeline:** Includes a 30-question evaluation dataset and a benchmark measuring retrieval improvements from reranking.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| PDF Processing | PyMuPDF |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Keyword Search | BM25 |
| Retrieval Fusion | Reciprocal Rank Fusion |
| Reranking | BAAI/bge-reranker-v2-m3 |
| Local LLM | Qwen 2.5 3B |
| LLM Runtime | Ollama |


## System Architecture

```mermaid
flowchart TD
    A[PDF Upload] --> B[PyMuPDF Text Extraction]
    B --> C[Text Chunking]
    C --> D[Embedding Generation]
    D --> E[(ChromaDB Vector Store)]
    C --> F[BM25 Keyword Index]

    G[User Question] --> H[Query Embedding]
    H --> I[Dense Vector Search]
    E --> I
    G --> J[BM25 Keyword Search]
    F --> J

    I --> K[Reciprocal Rank Fusion]
    J --> K
    K --> L[Cross-Encoder Reranking]
    L --> M[Top Relevant Chunks]
    M --> N[Qwen 2.5 3B via Ollama]
    G --> N
    N --> O[Grounded Answer]
    M --> P[Source References]
    O --> Q[Streamlit Interface]
    P --> Q
```

## Prerequisites

Before running AskMyDocs, make sure you have:

- Python 3.14.2 (tested).
- [Ollama](https://ollama.com/download) installed.
- Git installed.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/kartik666sahu-collab/askmydocs.git
cd askmydocs
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download the Local LLM

Pull the Qwen 2.5 3B model:

```bash
ollama pull qwen2.5:3b
```

### Additional Model Downloads

AskMyDocs also uses two models from Hugging Face:

- **Embedding model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- **Reranking model:** `BAAI/bge-reranker-v2-m3`

These models are downloaded automatically the first time the application runs. An internet connection is required for the initial downloads. Once downloaded, they can be loaded locally.

### 5. Start Ollama

Make sure the Ollama service is running:

```bash
ollama serve
```

Keep this terminal session running.

### 6. Launch AskMyDocs

Open another terminal, activate the virtual environment, navigate to the project directory, and run:

```bash
streamlit run app.py
```

The application will open in your browser, usually at:

```text
http://localhost:8501
```

### 7. Use the Application

1. Upload a PDF document.
2. Click **Process PDF** to extract, chunk, embed, and index its contents.
3. Enter a question about the document.
4. Click **Ask** to receive an answer with relevant source references.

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

The evaluation dataset contains 30 questions:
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

Cross-encoder reranking improved evidence phrase recall by 19.79 percentage points and complete evidence recall by 14.29 percentage points on the evaluated dataset.

All 28 answerable questions had their configured evidence phrases represented in the top 5 reranked chunks.

#### Evaluation Limitations

- Evidence phrase recall uses exact keyword/phrase matching after whitespace normalization. It is not a semantic relevance metric.
- Evidence phrases were manually defined using the source document.
- The benchmark evaluates one government guidelines PDF and 28 answerable questions.
- Results do not guarantee equivalent performance on unseen questions or documents.
- The benchmark measures retrieval evidence coverage, not final answer accuracy.

### Evaluation Note

These results represent performance on the current 30-question test dataset. They do not guarantee 100% accuracy on unseen questions or documents. Keyword-based retrieval evaluation and automated LLM judging have limitations, so further manual validation is necessary.
