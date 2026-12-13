
from backend.keyword_search import keyword_search

question = "What are the three objectives of the PMJVK scheme?"

results = keyword_search(question, n_results=10)

for rank, chunk in enumerate(results, start=1):
    print(f"\nRank: {rank}")
    print(f"Page: {chunk['page']}")
    print(f"Chunk ID: {chunk['chunk_id']}")
    print(f"BM25 Score: {chunk['bm25_score']}")
    print(f"Text: {chunk['text'][:400]}")
