"""PII scanner: column-name + regex + spaCy NER."""
from dataclasses import dataclass
from enum import Enum
import re
import spacy


class ColumnPIIType(str, Enum):
    EMAIL = "email"
    PHONE = "phone"
    NAME = "name"
    ADDRESS = "address"
    DOB = "dob"
    NAME_IN_FREE_TEXT = "name_in_free_text"


@dataclass
class PIIFinding:
    table: str
    column: str
    pii_type: ColumnPIIType
    detection_source: str   # "name", "regex", "ner"


NAME_PATTERNS = {
    ColumnPIIType.EMAIL: re.compile(r"\b(e?mail|email_address)\b", re.I),
    ColumnPIIType.PHONE: re.compile(r"\b(phone|phone_number|tel|mobile)\b", re.I),
    ColumnPIIType.NAME: re.compile(r"\b(name|full_name|first_name|last_name)\b", re.I),
    ColumnPIIType.ADDRESS: re.compile(r"\b(address|street|city|zip)\b", re.I),
    ColumnPIIType.DOB: re.compile(r"\b(dob|birth|birthday|date_of_birth)\b", re.I),
}

VALUE_PATTERNS = {
    ColumnPIIType.EMAIL: re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    ColumnPIIType.PHONE: re.compile(r"\b(?:\+?\d[\s\-()]*){7,15}\b"),
}

_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


def _matches_name_pattern(col: str) -> ColumnPIIType | None:
    for pii_type, pattern in NAME_PATTERNS.items():
        if pattern.search(col):
            return pii_type
    return None


def _matches_value_pattern(values: list) -> ColumnPIIType | None:
    sample = [str(v) for v in values[:20] if v is not None]
    if not sample:
        return None
    for pii_type, pattern in VALUE_PATTERNS.items():
        hits = sum(1 for s in sample if pattern.search(s))
        if hits / len(sample) > 0.5:
            return pii_type
    return None


def _scan_free_text(values: list) -> list[ColumnPIIType]:
    nlp = _get_nlp()
    sample = [str(v) for v in values[:50] if v is not None]
    if not sample:
        return []
    found: set[ColumnPIIType] = set()
    for text in sample:
        if len(text) > 500:
            text = text[:500]
        doc = nlp(text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                found.add(ColumnPIIType.NAME_IN_FREE_TEXT)
            if ent.label_ == "GPE":
                # geographic; we don't classify it as PII by itself here
                pass
    return list(found)


def scan_table(table_name: str, rows: list[dict]) -> list[PIIFinding]:
    findings: list[PIIFinding] = []
    if not rows:
        return findings
    columns = list(rows[0].keys())
    for col in columns:
        values = [r.get(col) for r in rows]

        # 1. column-name match
        name_match = _matches_name_pattern(col)
        if name_match is not None:
            findings.append(PIIFinding(table_name, col, name_match, "name"))
            continue

        # 2. value-pattern match (only worth it for text-like columns)
        if any(isinstance(v, str) for v in values):
            value_match = _matches_value_pattern(values)
            if value_match is not None:
                findings.append(PIIFinding(table_name, col, value_match, "regex"))
                continue

        # 3. free-text NER (cheap heuristic: only run if column has long-ish strings)
        if any(isinstance(v, str) and len(v) > 20 for v in values):
            for pii in _scan_free_text(values):
                findings.append(PIIFinding(table_name, col, pii, "ner"))

    return findings
