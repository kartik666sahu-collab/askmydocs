from backend.llm import evaluate_answer


question = "What is the funding ratio for North-Eastern and Himalayan States under PMJVK?"

expected_answer = "90% Centre and 10% State."

actual_answer = "The Centre provides 90% funding and the State provides 10%."

result = evaluate_answer(
    question,
    expected_answer,
    actual_answer
)

print("Evaluation result:", result)