import json
import re
from backend.main import ask_question
from backend.llm import evaluate_answer


def main():
    with open("data/evaluation_questions.json", "r") as file:
        questions = json.load(file)

    completed = 0
    total_passed = 0
    llm_passed = 0
    answerable_total = 0
    retrieval_hits = 0

    try:
        for item in questions:
            result = ask_question(item["question"])
            actual_answer = result["answer"].lower()

            if item["type"] != "unanswerable":
                answerable_total += 1
                retrieval_keywords = item.get("retrieval_keywords", item["expected_keywords"])
                context_text = " ".join(
                    chunk["text"].lower() for chunk in result.get("chunks", [])
                )
                context_text = re.sub(r"\s+", " ", context_text)
                if all(kw.lower() in context_text for kw in retrieval_keywords):
                    retrieval_hits += 1
                else:
                    missing_keywords = [
                        kw for kw in retrieval_keywords
                        if kw.lower() not in context_text
                    ]

                    print("\nRETRIEVAL RECALL FAILED:")
                    print("Question:", item["question"])
                    print("Missing keywords:", missing_keywords)
            llm_result = evaluate_answer(
                item["question"],
                item["expected_answer"],
                result["answer"],
            )
            if llm_result != "PASS":
                print("\nLLM JUDGE DISAGREEMENT")
                print("Expected:", item["expected_answer"])
                print("Actual:", result["answer"])
                print("FAILED QUESTION:", item["question"])
            else:
                llm_passed += 1

            expected_keywords = item["expected_keywords"]
            matched_keywords = [
                kw for kw in expected_keywords if kw.lower() in actual_answer
            ]
            passed = len(matched_keywords) == len(expected_keywords)
            if passed:
                total_passed += 1

            completed += 1

            print("\nQuestion:", item["question"])
            print("Type:", item["type"])
            print("Matched keywords:", matched_keywords)
            missing_keywords = [
                kw for kw in expected_keywords
                if kw.lower() not in actual_answer
            ]

            print("Missing keywords:", missing_keywords)
            print("Status:", "PASS" if passed else "FAIL")
            print("LLM Evaluation:", llm_result)
            print("-" * 60)
    except KeyboardInterrupt:
        print("\nEvaluation interrupted by user; printing partial summary.")

    if completed == 0:
        print("\nNo questions completed.")
        return

    print("\nEvaluation Summary")
    print("Completed questions:", f"{completed}/{len(questions)}")
    print("Exact Keyword Matches:", total_passed)
    print("Exact Keyword Mismatches:", completed - total_passed)
    print("Exact Keyword Coverage:", f"{(total_passed / completed) * 100:.2f}%")

    if answerable_total > 0:
        print(
            "Retrieval Recall (answerable):",
            f"{retrieval_hits}/{answerable_total} ({(retrieval_hits / answerable_total) * 100:.2f}%)",
        )

    print("\nLLM Evaluation Summary")
    print("Passed:", llm_passed)
    print("Failed:", completed - llm_passed)
    print("Score:", f"{(llm_passed / completed) * 100:.2f}%")


if __name__ == "__main__":
    main()
