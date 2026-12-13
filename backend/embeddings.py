from sentence_transformers import SentenceTransformer
import math


# Load the embedding model (prefer local cache to avoid network delays when offline)
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
try:
    model = SentenceTransformer(MODEL_NAME, local_files_only=True)
except OSError:
    model = SentenceTransformer(MODEL_NAME)


def generate_embeddings(texts):

    embeddings = model.encode(texts)

    return embeddings.tolist()


def cosine_similarity(vector_a, vector_b):

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        raise ValueError("Cannot compare zero vectors")

    similarity = dot_product / (magnitude_a * magnitude_b)

    return similarity



if __name__ == "__main__":

    sentences = [
        "Farmers receive financial assistance.",
        "Eligible farmers get monetary support.",
        "The weather is cloudy today."
    ]

    vectors = generate_embeddings(sentences)

    print("Total embeddings:", len(vectors))
    print("Vector dimensions:", len(vectors[0]))

    print("\nCosine Similarity:")

    for i in range(len(sentences)):
        for j in range(i + 1, len(sentences)):

            score = cosine_similarity(
                vectors[i],
                vectors[j]
            )

            print(
                f"Sentence {i+1} vs Sentence {j+1}: "
                f"{score:.4f}"
            )
