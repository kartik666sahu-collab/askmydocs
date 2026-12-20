
import argparse
import json
import re
from pathlib import Path

from backend.embeddings import generate_embeddings
from backend.vector_store import search_documents
from backend.keyword_search import keyword_search
from backend.main import _rrf_fuse
from backend.reranker import rerank_chunks


QUESTION_FILES = [
    Path("data/evaluation_questions.json"),
    Path("data/cloud_computing_test_questions.json"),
]


def normalize_text(text):
    return re.sub(r"\s+", " ", text.lower())


def calculate_evidence_recall(chunks, keywords):
    context = normalize_text(
        " ".join(chunk["text"] for chunk in chunks)
    )

    matched = [
        keyword for keyword in keywords
        if normalize_text(keyword) in context
    ]

    return len(matched), len(keywords), matched


def find_complete_evidence_rank(chunks, keywords):
    """Find the smallest k where the top-k chunks cover all evidence phrases."""
    covered = set()
    normalized_keywords = {
        keyword: normalize_text(keyword)
        for keyword in keywords
    }

    for rank, chunk in enumerate(chunks, start=1):
        context = normalize_text(chunk["text"])

        for keyword, normalized_keyword in normalized_keywords.items():
            if normalized_keyword in context:
                covered.add(keyword)

        if len(covered) == len(keywords):
            return rank

    return None


def load_questions():
    questions = []

    for path in QUESTION_FILES:
        if not path.exists():
            raise FileNotFoundError(
                f"Question file not found: {path}"
            )

        with path.open("r") as file:
            questions.extend(json.load(file))

    return questions


def evaluate_question(item):
    question = item["question"]
    keywords = item.get(
        "retrieval_keywords",
        item["expected_keywords"]
    )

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

    before_chunks = rrf_candidates[:5]

    after_ranked = rerank_chunks(
        question,
        rrf_candidates
    )

    after_chunks = after_ranked[:5]

    before_count, total, _ = calculate_evidence_recall(
        before_chunks,
        keywords
    )

    after_count, _, _ = calculate_evidence_recall(
        after_chunks,
        keywords
    )

    before_rank = find_complete_evidence_rank(
        rrf_candidates,
        keywords
    )

    after_rank = find_complete_evidence_rank(
        after_ranked,
        keywords
    )

    return {
        "before_count": before_count,
        "after_count": after_count,
        "total": total,
        "before_rank": before_rank,
        "after_rank": after_rank,
    }


def print_summary(results, split_name):
    total_questions = len(results)

    if total_questions == 0:
        print(f"\nNo answerable questions in split: {split_name}")
        return

    before_matched = sum(r["before_count"] for r in results)
    after_matched = sum(r["after_count"] for r in results)
    total_keywords = sum(r["total"] for r in results)

    before_complete = sum(
        r["before_count"] == r["total"] for r in results
    )

    after_complete = sum(
        r["after_count"] == r["total"] for r in results
    )

    print("\n" + "=" * 60)
    print(f"RERANKING BENCHMARK — {split_name.upper()} SPLIT")
    print("=" * 60)

    print(
        f"Questions evaluated: {total_questions}"
    )

    print(
        "Before reranking — Evidence phrase recall: "
        f"{before_matched}/{total_keywords} "
        f"({before_matched / total_keywords * 100:.2f}%)"
    )

    print(
        "After reranking — Evidence phrase recall:  "
        f"{after_matched}/{total_keywords} "
        f"({after_matched / total_keywords * 100:.2f}%)"
    )

    print(
        "Before reranking — Complete evidence recall: "
        f"{before_complete}/{total_questions} "
        f"({before_complete / total_questions * 100:.2f}%)"
    )

    print(
        "After reranking — Complete evidence recall:  "
        f"{after_complete}/{total_questions} "
        f"({after_complete / total_questions * 100:.2f}%)"
    )

    for label, rank_key in [
        ("Before reranking", "before_rank"),
        ("After reranking", "after_rank"),
    ]:
        print(f"\n{label}:")

        for k in (1, 3, 5, 10):
            complete = sum(
                r[rank_key] is not None and r[rank_key] <= k
                for r in results
            )

            print(
                f"  Complete evidence by k={k}: "
                f"{complete}/{total_questions} "
                f"({complete / total_questions * 100:.2f}%)"
            )

        reciprocal_ranks = [
            1 / r[rank_key] if r[rank_key] is not None else 0
            for r in results
        ]

        mrr = sum(reciprocal_ranks) / total_questions

        print(f"  MRR: {mrr:.4f}")


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate retrieval and reranking performance."
    )

    parser.add_argument(
        "--split",
        choices=["dev", "test", "all"],
        default="all",
        help="Question split to evaluate."
    )

    args = parser.parse_args()

    questions = load_questions()

    selected_questions = [
        item for item in questions
        if args.split == "all" or item.get("split") == args.split
    ]

    if not selected_questions:
        raise ValueError(
            f"No questions found for split: {args.split}"
        )

    results = []

    for index, item in enumerate(selected_questions, start=1):
        if item["type"] == "unanswerable":
            continue

        result = evaluate_question(item)
        results.append(result)

        print(
            f"[{index}/{len(selected_questions)}] "
            f"{item['question']}"
        )

        print(
            f"  Evidence recall: "
            f"{result['before_count']}/{result['total']} before, "
            f"{result['after_count']}/{result['total']} after"
        )

        print(
            f"  First complete evidence rank: "
            f"{result['before_rank'] or 'Not found'} before, "
            f"{result['after_rank'] or 'Not found'} after"
        )

    print_summary(results, args.split)


if __name__ == "__main__":
    main()
