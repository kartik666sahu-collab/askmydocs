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