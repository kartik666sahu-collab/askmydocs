import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen2.5:3b"


def _call_ollama(prompt, model=DEFAULT_MODEL, temperature=0):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        },
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def generate_search_query(question):
    prompt = f"""You are a search keyword generator for Indian government documents.

Extract and generate useful search concepts from the user's question.

Rules:
1. Return keywords and short phrases only.
2. Never expand or rewrite acronyms.
3. Never invent government scheme names.
4. Do not introduce new entities or organisations.
5. Include relevant synonyms and technical terminology.
6. Do not answer the question.
7. Return only a comma-separated list of search concepts.

User question:
{question}

Search concepts:"""

    return _call_ollama(prompt)


def generate_answer(question, retrieved_chunks):
    context = "\n\n---\n\n".join(chunk["text"] for chunk in retrieved_chunks)

    prompt = f"""You are AskMyDocs, an assistant that answers questions using provided government documents.

Rules:
1. Answer using only the provided context. Do not invent facts or infer beyond what is explicitly stated.
2. Match the exact subject, category, or condition asked about in the question (for example, specific regions, organisation types, or earmarked resource shares).
3. Keep distinct concepts separate:
   - Never confuse an earmarked resource/fund allocation percentage (e.g., percentage of overall resources dedicated to a sector or group) with a Centre-State cost-sharing ratio.
   - When stating a Centre-State funding ratio, write both shares explicitly (e.g., "60% Centre and 40% State" or "90% Centre and 10% State").
4. Preserve exact numbers, ranges, percentages, and key phrases from the question and context (e.g., "around 80%", "33-40%", "100%").
5. Strict grounding for unmentioned specifics:
   - If the specific subject asked about (such as a particular year, figure, or specific item/benefit) is NOT explicitly mentioned in the context, do NOT infer an answer from general rules or from absence of mention.
   - Reply with exactly:
     "I could not find this information in the provided document."
6. Answer in clear, complete sentences (never a bare number alone):
   - Explicitly state the subject, figure/percentage, and responsible entity (e.g., Centre or State), preserving exact terms from the question and context.
   - When a provision states both what is prohibited and what is required or allowed instead (such as allowing only community assets instead of individual projects), state both parts in full.
   - Do not include source citations, passage numbers, or page numbers.

Context:
{context}

Question:
{question}

Answer using only the provided context:"""

    return _call_ollama(prompt)


def evaluate_answer(question, expected_answer, actual_answer):
    prompt = f"""You are an evaluator for a government document question-answering system.

Compare the generated answer with the expected answer.

Question:
{question}

Expected answer:
{expected_answer}

Generated answer:
{actual_answer}

Rules:
1. Evaluate factual correctness and semantic equivalence, not exact wording.
2. Accept an answer if it contains the expected information within a longer or more detailed sentence.
3. Accept different sentence structures and equivalent positive/negative phrasings when they communicate the same factual meaning.
4. Accept equivalent numerical expressions, such as "around 80%" and "80% of the resources..." or "80%".
5. Accept additional accurate details (such as "FY 2021-22 to 2025-26" alongside "15th Finance Commission Cycle").
6. Mark FAIL if important facts, numbers, percentages, entities, or relationships are wrong (for example, turning an overall resource allocation into a Centre-State share), or if the answer contradicts the expected answer.
7. If the expected answer states that the information is unavailable, the generated answer must also state that it is unavailable.

Return only one word: PASS or FAIL."""

    raw = _call_ollama(prompt).upper()
    first_token = raw.split()[0].strip(".,:;!?") if raw else ""
    if first_token in ("PASS", "FAIL"):
        return first_token
    return "PASS" if "PASS" in raw and "FAIL" not in raw else "FAIL"
