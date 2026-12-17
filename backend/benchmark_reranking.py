
import json
import re

from backend.embeddings import generate_embeddings
from backend.vector_store import search_documents
from backend.keyword_search import keyword_search
from backend.main import _rrf_fuse
from backend.reranker import rerank_chunks


def calculate_evidence_recall(chunks, keywords):
    context = " ".join(chunk["text"].lower() for chunk in chunks)
    context = re.sub(r"\s+", " ", context)

    matched = [
        keyword for keyword in keywords
        if keyword.lower() in context
    ]

    return len(matched), len(keywords), matched


def main():
    with open("data/evaluation_questions.json", "r") as file:
        questions = json.load(file)

    before_matched = 0
    after_matched = 0
    total_keywords = 0

    before_complete = 0
    after_complete = 0
    answerable_total = 0

    for item in questions:
        if item["type"] == "unanswerable":
            continue

        question = item["question"]
        keywords = item.get(
            "retrieval_keywords",
            item["expected_keywords"]
        )

        # Retrieve the same candidate pool for both comparisons.
        query_embedding = generate_embeddings([question])[0]

        dense_results = search_documents(
            query_embedding,
            n_results=30
        )

        bm25_results = keyword_search(
            question,
            n_results=30
        )

        rrf_candidates = _rrf_fuse(
            dense_results,
            bm25_results
        )[:30]

        # Before reranking: top 5 RRF candidates.
        before_chunks = rrf_candidates[:5]

        # After reranking: top 5 cross-encoder candidates.
        after_chunks = rerank_chunks(
            question,
            rrf_candidates
        )[:5]

        before_count, total, before_found = calculate_evidence_recall(
            before_chunks,
            keywords
        )

        after_count, _, after_found = calculate_evidence_recall(
            after_chunks,
            keywords
        )

        missing_after = [
            keyword for keyword in keywords
            if keyword.lower() not in re.sub(
                r"\s+",
                " ",
                " ".join(chunk["text"].lower() for chunk in after_chunks)
            )
        ]

        if missing_after:
            print("Missing after reranking:", missing_after)

        before_matched += before_count
        after_matched += after_count
        total_keywords += total

        if before_count == total:
            before_complete += 1

        if after_count == total:
            after_complete += 1

        answerable_total += 1

        print("\nQuestion:", question)
        print(
            f"Before reranking: {before_count}/{total} "
            f"evidence phrases found"
        )
        print(
            f"After reranking:  {after_count}/{total} "
            f"evidence phrases found"
        )

    if answerable_total == 0 or total_keywords == 0:
        print("No answerable questions with evidence keywords.")
        return

    print("\n" + "=" * 55)
    print("RERANKING BENCHMARK SUMMARY")
    print("=" * 55)

    print(
        "Before reranking — Evidence phrase recall:",
        f"{before_matched}/{total_keywords} "
        f"({before_matched / total_keywords * 100:.2f}%)"
    )

    print(
        "After reranking — Evidence phrase recall:",
        f"{after_matched}/{total_keywords} "
        f"({after_matched / total_keywords * 100:.2f}%)"
    )

    print(
        "Before reranking — Complete evidence recall:",
        f"{before_complete}/{answerable_total} "
        f"({before_complete / answerable_total * 100:.2f}%)"
    )

    print(
        "After reranking — Complete evidence recall:",
        f"{after_complete}/{answerable_total} "
        f"({after_complete / answerable_total * 100:.2f}%)"
    )


if __name__ == "__main__":
    main()
