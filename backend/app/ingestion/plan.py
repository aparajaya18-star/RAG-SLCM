import re
from collections import Counter

PAGE_NUMBER = re.compile(r"^(page|pg\.?|p\.)?\s*[-–—(]?\s*(\d+|[ivx]{1,6})\s*([-–—)]|(of|/)\s*\d+)?\s*$", re.I)
META = re.compile(
    r"^(course\s*(code|title|name)|credits?|l-?t-?p|total\s+(hours|credits|marks)|max(imum)?\.?\s*marks|"
    r"semester|academic\s*year|prerequisites?|department|faculty|university|institute|college)\b.*[:\d]",
    re.I,
)
HEADING = re.compile(
    r"^(course\s*(plan|outline|objectives?|outcomes?)|topics?|co addressed|syllabus|contents?|table of contents|index|references?|"
    r"reference books?|text\s*books?|books?|evaluation|assessment|grading|lecture plan|schedule)\s*:?$",
    re.I,
)
REFERENCE = re.compile(
    r"(\d+(st|nd|rd|th)\s+ed(ition)?\b|\bpubl(ishers?|\.)|\bed\.\)|\bvol\.?\s*[iv\d]|^\d+\.\s+[A-Z][\w.\s]+,)",
    re.I,
)
INITIALS = re.compile(r"^([A-Z]{2,4}\s*,\s*)+[A-Z]{2,4}$")
CONTACT = re.compile(r"(https?://|www\.|@\w+\.\w+)", re.I)
START = re.compile(r"^(lesson plan|self[- ]directed learning|course content|detailed syllabus|syllabus)\s*:?$", re.I)
STOP = re.compile(
    r"^(faculty|signature|references?|text\s*books?|research literature|nptel|mooc|virtual labs?|"
    r"assessment|in[- ]semester|end[- ]semester)\b",
    re.I,
)
MIN_SECTION_LINES = 3
MIN_LETTERS = 4
MIN_REPEAT_PAGES = 3

def key(line: str) -> str:
    return re.sub(r"\d+", "#", line.lower())

def repeated_lines(pages: list[list[str]]) -> set[str]:
    if len(pages) < MIN_REPEAT_PAGES:
        return set()
    seen = Counter(k for lines in pages for k in {key(line) for line in lines})
    threshold = max(MIN_REPEAT_PAGES, int(len(pages) * 0.4))
    return {k for k, count in seen.items() if count >= threshold}

def is_junk(line: str) -> bool:
    letters = sum(char.isalpha() for char in line)
    return (
        letters < MIN_LETTERS
        or bool(PAGE_NUMBER.match(line))
        or bool(META.match(line))
        or bool(HEADING.match(line))
        or bool(CONTACT.search(line))
        or bool(REFERENCE.search(line))
        or bool(INITIALS.match(line))
        or len(line.split()) < 2
        or (line.isupper() and letters > 0)
    )

def is_continuation(line: str, previous: str) -> bool:
    return bool(previous) and (line[0].islower() or previous.endswith((",", "-", "–")))

def in_sections(lines: list[str]) -> list[str]:
    picked, active = [], False
    for line in lines:
        if START.match(line):
            active = True
        elif STOP.match(line):
            active = False
        elif active:
            picked.append(line)
    return picked

def plan_lines(pages: list[str]) -> list[str]:
    split = [[" ".join(line.split()) for line in text.splitlines() if line.strip()] for text in pages]
    repeats = repeated_lines(split)
    merged = []
    for lines in split:
        for line in lines:
            if key(line) in repeats or PAGE_NUMBER.match(line) or CONTACT.search(line):
                continue
            if merged and is_continuation(line, merged[-1]):
                merged[-1] = f"{merged[-1]} {line}"
            else:
                merged.append(line)
    sections = [line for line in in_sections(merged) if not is_junk(line)]
    chosen = sections if len(sections) >= MIN_SECTION_LINES else [line for line in merged if not is_junk(line)]
    return list(dict.fromkeys(chosen))
