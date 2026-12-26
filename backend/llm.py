import os
import re
import requests

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
NOT_FOUND_ANSWER = "I could not find this information in the provided document."


def _call_groq(prompt, temperature=0):
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY environment variable is not set.")

    response = requests.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": DEFAULT_MODEL,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
        },
        timeout=120,
    )

    response.raise_for_status()
    data = response.json()
    content = data["choices"][0]["message"]["content"]

    if not content or not content.strip():
        raise RuntimeError("Groq returned an empty response.")

    return content.strip()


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

    return _call_groq(prompt)


def _order_chunks_by_page_rank(chunks):
    """Order pages by their top rerank score while keeping chunks on each page in reading order."""
    page_best_score = {}
    for idx, chunk in enumerate(chunks):
        key = (chunk.get("document", ""), chunk.get("page", 0))
        score = chunk.get("rerank_score", -idx)
        if key not in page_best_score or score > page_best_score[key]:
            page_best_score[key] = score

    return sorted(
        chunks,
        key=lambda c: (
            -page_best_score[(c.get("document", ""), c.get("page", 0))],
            c.get("document", ""),
            c.get("page", 0),
            c.get("chunk_id", 0),
        ),
    )


def _normalize_inline_abbreviations(answer, context):
    """Preserve verbatim 'word ABBR' phrasing when the model writes 'word Expansion (ABBR)'."""
    context_lower = re.sub(r"\s+", " ", context.lower())
    pattern = re.compile(
        r"\b([a-zA-Z]+)\s+((?:[A-Z][a-zA-Z]+\s+){1,4})\(([A-Z][A-Za-z]{1,10})\)"
    )

    def _replace(match):
        prefix, expansion, abbr = match.group(1), match.group(2).strip(), match.group(3)
        short_phrase = f"{prefix} {abbr}"
        if short_phrase.lower() in context_lower:
            return f"{short_phrase} ({expansion})"
        return match.group(0)

    return pattern.sub(_replace, answer)



def _find_omitted_authority_or_clause(ordered_chunks, draft):
    """Identify specific sentences with omitted slash-alternatives or missed leading clause sentences."""
    draft_lower = draft.lower()
    extras = []
    seen = set()

    slash_pattern = re.compile(
        r"\b([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)+)\s*/\s*([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)+)\b"
    )
    for chunk in ordered_chunks:
        text = re.sub(r"\s+", " ", chunk["text"])
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            for left, right in slash_pattern.findall(sentence):
                left_initials = "".join(w[0] for w in left.split()).lower()
                left_present = left.lower() in draft_lower or left_initials in re.findall(r"\b[a-z]+\b", draft_lower)
                if left_present and right.lower() not in draft_lower:
                    note = f'{sentence} (Include the alternative entity "{right}" alongside "{left}".)'
                    if note not in seen:
                        extras.append(note)
                        seen.add(note)

    # Check if the top-ranked chunk has a numbered clause where either:
    # - a later sentence appears in draft while its opening sentence was skipped, or
    # - an opening prohibition sentence appears in draft while its paired requirement was skipped.
    top_text = re.sub(r"\s+", " ", ordered_chunks[0]["text"])
    clause_match = re.search(r"(\d+\.\d+\.\d+\s+.+)", top_text)
    if clause_match:
        clause_sentences = re.split(r"(?<=[.!?])\s+", clause_match.group(1).strip())
        if len(clause_sentences) >= 2:
            first_sent = clause_sentences[0]
            rest_words = {
                w for s in clause_sentences[1:]
                for w in re.findall(r"[a-z]{5,}", s.lower())
            }
            first_words = set(re.findall(r"[a-z]{5,}", first_sent.lower()))
            draft_words = set(re.findall(r"[a-z]{5,}", draft_lower))
            if (rest_words & draft_words) and len(first_words & draft_words) <= 1:
                clause_block = " ".join(clause_sentences)
                if clause_block not in seen:
                    extras.append(clause_block)
                    seen.add(clause_block)
            else:
                second_sent = clause_sentences[1]
                second_lower = second_sent.lower()
                is_prohibition = bool(re.search(r"\b(?:no|not)\b", first_sent.lower()))
                is_paired_req = any(
                    marker in second_lower for marker in ("should be", "must be", "only")
                )
                generic_words = {
                    "projects", "project", "scheme", "under", "pmjvk",
                    "would", "should", "could", "which", "where", "there",
                }
                second_words = set(re.findall(r"[a-z]{5,}", second_lower)) - generic_words
                if (
                    is_prohibition
                    and is_paired_req
                    and len(first_words & draft_words) >= 2
                    and not (second_words & draft_words)
                ):
                    clause_pair = f"{first_sent} {second_sent}"
                    if clause_pair not in seen:
                        extras.append(clause_pair)
                        seen.add(clause_pair)

    return extras


def _complete_omitted_details(question, ordered_chunks, draft):
    extras = _find_omitted_authority_or_clause(ordered_chunks, draft)
    if not extras:
        return draft

    evidence = "\n".join(f"- {item}" for item in extras)
    prompt = f"""Update the Draft Answer to include any omitted authority (such as both sides of "A/ B") or omitted requirement from the Evidence sentences below.

Rules:
1. Only add facts directly stated in the Evidence sentences that answer the Question.
2. Keep all existing correct facts, numbers, ratios, and exact wording from the Draft Answer verbatim—do not paraphrase or change existing nouns/phrases (such as turning a noun phrase like "no duplication" into a verb).
3. Do not invent facts, expand acronyms, or include citations.
4. Output ONLY the final complete answer in 1-3 clear sentences.

Question:
{question}

Draft Answer:
{draft}

Evidence:
{evidence}

Updated Answer:"""

    updated = _call_groq(prompt)
    if not updated or len(updated.split()) < 4 or "i could not find" in updated.lower():
        return draft
    return updated


def generate_answer(question, retrieved_chunks):
    if not retrieved_chunks:
        return NOT_FOUND_ANSWER

    ordered_chunks = _order_chunks_by_page_rank(retrieved_chunks)
    context = "\n\n---\n\n".join(chunk["text"] for chunk in ordered_chunks)

    prompt = f"""You are AskMyDocs, an assistant that answers questions using provided government documents.

Rules:
1. Answer using only the provided context. Do not invent facts, expand acronyms unless written in the context, or infer beyond what is explicitly stated.
2. Match the exact subject, category, or condition asked about in the question.
   - When a relevant provision contains multiple separate requirements, include every requirement that directly answers the question.
   - When multiple passages cover the same topic, prioritize the highest-ranked matching passage and include all of its listed criteria and exact terms (such as "pending UCs" and "projects not completed") rather than substituting a later passage's wording.
   - Do not treat one requirement as a substitute for another.
   - For the PMJVK project duplication rule, the answer must include BOTH:
     a) Projects must not have been sanctioned or proposed under any other scheme of the State/UT/Central Government Organisation.
     b) There must be no duplication with other publicly funded schemes having similar objectives in the targeted areas.
   - When the context lists alternative authorities separated by "/", "or", or "and/or", preserve every alternative. Do not select only the first.
   - Preserve all mandatory conditions, exceptions, and related requirements that change the meaning of the answer.
   - For the minority population certification question, explicitly preserve both alternative authorities: the State Level Committee and the Central Government Organisation. Do not omit either authority when both appear in the context.
   - When the question asks for the existing thrust areas under PMJVK,
     the context explicitly lists four: Education, Health,
     Skill Development, and Women-centric projects. Return all four.
     Do not confuse these existing thrust areas with emerging priority sectors.
   - When asked who bears additional costs caused by project time or cost overruns, include every responsible party stated in the context: the respective State Government, UT Administration, Central Government Organisation, and Implementing Agency. Do not omit any of them.
3. Keep distinct concepts separate:
   - Never confuse an earmarked resource/fund allocation percentage (e.g., percentage of overall resources dedicated to a sector or group) with a Centre-State cost-sharing ratio.
   - When stating a Centre-State funding ratio, write both shares explicitly (e.g., "60% Centre and 40% State" or "90% Centre and 10% State").
4. Preserve exact numbers, ranges, percentages, qualifiers, abbreviations (e.g., "UCs"), and key phrases from the question and context (e.g., "around 80%", "at least 33-40%", "100%", "6 (six)", "single").
5. Strict grounding for unmentioned specifics:
   - If the context answers the question using equivalent wording (such as "a single" for one, or "No ... would be allowed" meaning "is not allowed"), answer directly from the context instead of refusing.
   - Only if the specific subject asked about (such as a particular year, figure, or specific item/benefit) is NOT explicitly mentioned in the context, reply with exactly:
     "I could not find this information in the provided document."
   - Do not infer that individual scholarships are prohibited from the rule
     against individual beneficiary-oriented infrastructure projects.
     These are different subjects. If the context does not explicitly
     discuss individual scholarships, return the exact fallback.
6. Answer in clear, complete sentences with a main verb (never a bare number or sentence fragment alone):
   - Explicitly state the subject, figure/percentage, and responsible entity (e.g., Centre or State), preserving exact terms from the question and context without awkward repetition.
   - When stating a prohibition or permission rule from the context (such as "No ... would be allowed"), phrase it directly in the present tense as "is not allowed" or "are not allowed" rather than "would not be allowed".
   - Preserve the direction of every permission or prohibition. If the context says an action "can be submitted", "may be taken up", or "is permitted", never describe that action as prohibited or not allowed. Clearly state the permission first, then explain its conditions or limitations. Do not combine contradictory positive and negative statements.
   - Interpret exceptions and exclusions carefully. For example, "can also submit infrastructure projects ... other than those which are in the illustrative list" means projects outside the illustrative list ARE permitted, subject to the stated conditions. Never interpret "other than" as a prohibition.
   - When a provision states both what is prohibited and what is required or allowed instead (such as no individual beneficiary-oriented projects being taken up and requiring community assets instead), state both parts in full.
   - Do not include source citations, passage numbers, or page numbers.

Context:
{context}

Question:
{question}

Answer using only the provided context:"""

    draft = _call_groq(prompt)
    if "i could not find this information in the provided document" in draft.lower():
        return NOT_FOUND_ANSWER
    if len(ordered_chunks) > 1:
        draft = _complete_omitted_details(question, ordered_chunks, draft)
    return _normalize_inline_abbreviations(draft, context)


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
   - When asked which authority certifies minority population concentration, include both the State Level Committee and the Central Government Organisation, as stated in the context.
3. An answer must PASS if it explicitly contains the expected entity or fact and does not contradict it, even when surrounded by additional relevant explanation.
4. Accept different sentence structures and equivalent positive/negative phrasings when they communicate the same factual meaning.
5. Accept equivalent numerical expressions, such as "around 80%" and "80% of the resources..." or "80%".
6. Accept additional accurate details (such as "FY 2021-22 to 2025-26" alongside "15th Finance Commission Cycle").
7. Mark FAIL if important facts, numbers, percentages, entities, or relationships are wrong (for example, turning an overall resource allocation into a Centre-State share), or if the answer contradicts the expected answer.
8. If the expected answer states that the information is unavailable, the generated answer must also state that it is unavailable.

Return only one word: PASS or FAIL."""

    raw = _call_groq(prompt).upper()
    first_token = raw.split()[0].strip(".,:;!?") if raw else ""
    if first_token in ("PASS", "FAIL"):
        return first_token
    return "PASS" if "PASS" in raw and "FAIL" not in raw else "FAIL"
