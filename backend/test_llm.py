from backend.retrieval import retrieve_documents
from backend.llm import generate_answer

# 1. Ask a question
question = "What is the objective of PMJVK?"

# 3. Retrieve relevant passages
retrieved_chunks = retrieve_documents(
    question,
    n_results=5
)

# 4. Check whether relevant passages were found
if not retrieved_chunks:
    print("\nAskMyDocs Answer:")
    print("I could not find relevant information in the provided documents.")
    exit()

# 5. Generate the answer
answer = generate_answer(question, retrieved_chunks)

print("\nQuestion:", question)
print("\nAskMyDocs Answer:")
print(answer)

# 6. Display unique sources
print("\nSources:")

seen_sources = set()

for chunk in retrieved_chunks:
    source = (chunk["document"], chunk["page"])

    if source not in seen_sources:
        print(f"- {chunk['document']} | Page {chunk['page']}")
        seen_sources.add(source)