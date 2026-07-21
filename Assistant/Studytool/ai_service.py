"""
ai_service.py — Gemini Flash integration for the AI Study Assistant.

Provides three functions:
  - generate_flashcards(topic_name)  → list of {question, answer} dicts
  - generate_quiz_questions(topic_name) → list of {question, correct_answer, subtopic} dicts
  - check_answer_semantic(question, correct_answer, student_answer)
      → dict {is_correct: bool, feedback: str}
"""

import json
import logging
import re

import google.generativeai as genai
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_model():
    genai.configure(api_key=settings.GEMINI_API_KEY)
    return genai.GenerativeModel("gemini-3.1-flash-lite")


def _extract_json(text: str):
    """Strip markdown fences and parse JSON from model output."""
    # Remove ```json ... ``` or ``` ... ``` wrappers
    text = re.sub(r"```(?:json)?", "", text).strip().strip("`").strip()
    # Find the outermost JSON array or object
    match = re.search(r"(\[.*\]|\{.*\})", text, re.DOTALL)
    if match:
        text = match.group(1)
    return json.loads(text)


def generate_flashcards(topic_name: str) -> list[dict]:
    """
    Call Gemini Flash to generate 10 study flashcard notes for topic_name.

    Returns a list of dicts:
        [{"question": "...", "answer": "..."}, ...]
    """
    model = _get_model()

    prompt = f"""You are an expert educator. Generate exactly 10 study flashcards for the topic: "{topic_name}".

Each flashcard should cover a key concept, term, or idea from this topic.
The "question" should be a clear, concise concept title or question.
The "answer" should be a rich, informative explanation (2–4 sentences) that reads like study notes.

Return ONLY a valid JSON array, no extra text, no markdown. Format:
[
  {{"question": "concept or question here", "answer": "detailed explanation here"}},
  ...
]
"""
    response = model.generate_content(prompt)
    return _extract_json(response.text)


def generate_quiz_questions(topic_name: str) -> list[dict]:
    """
    Call Gemini Flash to generate exactly 10 quiz questions for topic_name.

    Returns a list of dicts:
        [{"question": "...", "correct_answer": "...", "subtopic": "..."}, ...]
    """
    model = _get_model()

    prompt = f"""You are an expert educator. Generate exactly 10 quiz questions for the topic: "{topic_name}".

Rules:
- Each question must test understanding of a specific concept within this topic.
- The "correct_answer" must be a short, precise answer (1–2 sentences max).
- The "subtopic" must be a short label (2–5 words) identifying which sub-area of the topic the question covers.
- Questions should vary in difficulty and cover different subtopics.

Return ONLY a valid JSON array, no extra text, no markdown. Format:
[
  {{
    "question": "What is ...?",
    "correct_answer": "...",
    "subtopic": "Sub-area label"
  }},
  ...
]
"""
    response = model.generate_content(prompt)
    return _extract_json(response.text)


# ── Semantic answer checking ──────────────────────────────────────────


def _keyword_fallback(correct_answer: str, student_answer: str) -> dict:
    """
    Simple keyword-overlap fallback used when the Gemini call fails.
    Considers an answer correct if ≥40% of meaningful words in the
    correct answer appear in the student's answer (case-insensitive).
    """
    stop_words = {
        'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been',
        'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
        'would', 'could', 'should', 'may', 'might', 'shall', 'can',
        'of', 'in', 'on', 'at', 'to', 'for', 'with', 'by', 'from',
        'up', 'about', 'into', 'through', 'during', 'and', 'or',
        'but', 'not', 'it', 'its', 'that', 'this', 'which', 'so',
    }
    def keywords(text):
        words = re.findall(r'\b[a-zA-Z0-9]+\b', text.lower())
        return [w for w in words if w not in stop_words and len(w) > 2]

    correct_kws = set(keywords(correct_answer))
    student_kws = set(keywords(student_answer))

    if not correct_kws:
        # No meaningful keywords — fall back to simple string comparison
        is_correct = student_answer.strip().lower() == correct_answer.strip().lower()
        return {'is_correct': is_correct, 'feedback': 'Exact match required.'}

    overlap = correct_kws & student_kws
    ratio = len(overlap) / len(correct_kws)
    is_correct = ratio >= 0.40

    feedback = (
        f"Matched {len(overlap)}/{len(correct_kws)} key concepts "
        f"({'✓ Correct' if is_correct else '✗ Needs more detail'})."
    )
    return {'is_correct': is_correct, 'feedback': feedback}


def check_answer_semantic(question: str, correct_answer: str, student_answer: str) -> dict:
    """
    Use Gemini to evaluate whether a student's answer is semantically
    correct (i.e., captures the same meaning as the correct answer).

    Returns:
        {
          "is_correct": bool,
          "feedback":   str   # short explanation shown to the student
        }
    """
    if not student_answer or not student_answer.strip():
        return {'is_correct': False, 'feedback': 'No answer provided.'}

    prompt = f"""You are a strict but fair academic evaluator.

Question: {question}
Correct Answer: {correct_answer}
Student Answer: {student_answer}

Task:
1. Decide if the student's answer is CORRECT based on semantic meaning, not exact wording.
   - The student does NOT need to use the exact same words.
   - Synonyms, paraphrasing, and equivalent explanations should be accepted.
   - Partial credit is NOT allowed — decide strictly correct or incorrect.
   - Mark as CORRECT if the core idea / key concept is captured accurately.
   - Mark as INCORRECT only if the student's answer is factually wrong, irrelevant, or clearly incomplete.

2. Write ONE short feedback sentence (max 15 words) explaining your decision.

Return ONLY valid JSON, no extra text:
{{"is_correct": true or false, "feedback": "your short feedback here"}}"""

    try:
        model = _get_model()
        response = model.generate_content(prompt)
        result = _extract_json(response.text)
        return {
            'is_correct': bool(result.get('is_correct', False)),
            'feedback': str(result.get('feedback', '')),
        }
    except Exception as exc:
        logger.warning("Semantic answer check failed, using keyword fallback: %s", exc)
        return _keyword_fallback(correct_answer, student_answer)
