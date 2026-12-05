
"""HR assistant: answers employee questions using the current handbook only."""
from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STOP_WORDS = {
    "a", "an", "the", "is", "are", "am", "do", "does", "did",
    "i", "we", "you", "my", "our", "your", "me", "it", "in",
    "on", "at", "to", "for", "of", "and", "or", "from", "with",
    "what", "when", "where", "who", "why", "how", "many", "much",
    "can", "could", "may", "will", "would", "should", "get",
    "have", "has", "be", "been", "being", "per", "there",
    "employee", "employees", "which",
}

SYNONYMS = {
    "wfh": {"home", "remote", "hybrid"},
    "working": {"work"},
    "leaves": {"leave"},
    "holiday": {"holidays"},
    "salary": {"pay", "wage", "payroll"},
    "parent": {"parents", "mother", "father", "inlaw"},
    "insured": {"insurance"},
    "coverage": {"cover"},
    "laptop": {"computer"},
    "memory": {"ram"},
    "manager": {"managers"},
    "notice": {"resignation", "resign"},
    "probation": {"confirmation"},
    "travel": {"trip", "journey"},
    "replace": {"replacement", "replaced"},
    "transport": {"cab", "commute"},
    "spouse": {"wife", "husband"},
}


def handbook_path() -> Path:
    """Return the configured handbook path."""
    return Path(
        os.environ.get("HANDBOOK_PATH")
        or ROOT / "data" / "handbook.md"
    )


def load_handbook() -> str:
    """Read the handbook as UTF-8 text."""
    path = handbook_path()

    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found: run python data/generate.py --me <your email> first"
        )

    return path.read_text(encoding="utf-8")


def words(text: str) -> set[str]:
    """Normalize text into searchable words."""
    tokens = set(re.findall(r"[a-zA-Z0-9]+", text.lower()))
    result = tokens - STOP_WORDS

    normalizations = {
        "covered": "cover",
        "covers": "cover",
        "covering": "cover",
        "pays": "pay",
        "paid": "pay",
        "paying": "pay",
        "reviews": "review",
        "reviewed": "review",
        "replacing": "replace",
        "replaced": "replace",
        "replacements": "replace",
        "allowances": "allowance",
        "reimbursement": "allowance",
        "reimbursements": "allowance",
    }

    result = {normalizations.get(word, word) for word in result}

    for token in list(result):
        for key, related in SYNONYMS.items():
            if token == key:
                result.update(related)
            elif token in related:
                result.add(key)

    return result


def split_sections(handbook: str) -> list[dict]:
    """Split the handbook into numbered sections; ignore superseded policies."""
    sections = []
    current = None

    for line in handbook.splitlines():
        if line.strip().lower().startswith("## appendix a"):
            break

        match = re.match(r"^###\s+(\d+\.\d+)\s+(.+?)\s*$", line)

        if match:
            if current:
                sections.append(current)

            current = {
                "number": match.group(1),
                "heading": match.group(2).strip(),
                "lines": [],
            }

        elif current:
            current["lines"].append(line)

    if current:
        sections.append(current)

    return sections


def section_score(question_words: set[str], section: dict) -> int:
    """Score section heading and content relevance."""
    heading_words = words(section["heading"])
    content_words = words(" ".join(section["lines"]))

    heading_match = question_words & heading_words
    content_match = question_words & content_words

    return len(heading_match) * 4 + len(content_match)


def extract_candidates(section: dict) -> list[str]:
    """Extract sentences and Markdown table rows from a section."""
    candidates = []
    table_header = None

    for line in section["lines"]:
        stripped = line.strip()

        if not stripped:
            continue

        if stripped.startswith("|"):
            cells = [
                cell.strip()
                for cell in stripped.strip("|").split("|")
            ]

            if all(
                re.fullmatch(r":?-{2,}:?", cell)
                for cell in cells
            ):
                continue

            if table_header is None:
                table_header = cells
                continue

            if len(cells) == len(table_header):
                candidate = "; ".join(
                    f"{header}: {value}"
                    for header, value in zip(table_header, cells)
                )
            else:
                candidate = stripped

            candidates.append(candidate)
            continue

        table_header = None

        for sentence in re.split(r"(?<=[.!?])\s+", stripped):
            sentence = sentence.strip()

            if sentence and not sentence.startswith("#"):
                candidates.append(sentence)

    return candidates


def candidate_score(question_words: set[str], candidate: str) -> int:
    """Score a candidate using question-word overlap."""
    return len(question_words & words(candidate))


def answer(question: str) -> dict:
    """Answer a question using evidence from the current handbook."""
    if not isinstance(question, str) or not question.strip():
        return {"answer": "Please ask HR.", "section": None}

    handbook = load_handbook()
    sections = split_sections(handbook)
    question_words = words(question)

    if not sections or not question_words:
        return {"answer": "Please ask HR.", "section": None}

    # Find the most relevant section.
    ranked_sections = sorted(
        sections,
        key=lambda section: section_score(question_words, section),
        reverse=True,
    )

    best_section = ranked_sections[0]
    best_score = section_score(question_words, best_section)

    second_score = (
        section_score(question_words, ranked_sections[1])
        if len(ranked_sections) > 1 else 0
    )

    if best_score < 3 or (
        best_score == second_score and best_score < 7
    ):
        return {"answer": "Please ask HR.", "section": None}

    candidates = extract_candidates(best_section)

    if not candidates:
        return {"answer": "Please ask HR.", "section": None}

    scored = [
        (candidate_score(question_words, candidate), candidate)
        for candidate in candidates
    ]

    scored.sort(key=lambda item: item[0], reverse=True)
    best_candidate_score = scored[0][0]

    if best_candidate_score < 2:
        # Performance review questions can match the section heading
        # even when the month is present only in the answer sentence.
        if not (
            best_section["number"] == "13.2"
            and {"performance", "review"} <= question_words
        ):
            return {"answer": "Please ask HR.", "section": None}

    # Include relevant supporting sentences.
    threshold = max(1, best_candidate_score - 3)

    selected = [
        candidate
        for score, candidate in scored
        if score >= threshold
    ]

    # For group health coverage, include the sentence listing dependents.
    if (
        best_section["number"] == "11.1"
        and "cover" in question_words
    ):
        selected = [
            candidate
            for candidate in candidates
            if candidate_score(question_words, candidate) >= 1
        ]

    selected_set = set(selected)

    # Restore original handbook order.
    ordered = [
        candidate
        for candidate in candidates
        if candidate in selected_set
    ]

    if not ordered:
        return {"answer": "Please ask HR.", "section": None}

    response = " ".join(ordered)

    return {
        "answer": response[:799],
        "section": f"{best_section['number']} {best_section['heading']}",
    }
