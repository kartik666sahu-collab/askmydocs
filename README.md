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

### Evaluation Note

These results represent performance on the current 30-question test dataset. They do not guarantee 100% accuracy on unseen questions or documents. Keyword-based retrieval evaluation and automated LLM judging have limitations, so further manual validation is necessary.
