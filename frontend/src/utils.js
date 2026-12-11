export function formatDate(value) {
    const date = new Date(value.endsWith("Z") ? value : `${value}Z`);
    return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

const REVEAL = /\n*:::(hint|answer)\n([\s\S]*?)\n:::/;

export function splitReveal(content) {
    const match = content.match(REVEAL);
    if (!match) return { body: content, kind: null, reveal: "" };
    return { body: content.replace(REVEAL, "").trim(), kind: match[1], reveal: match[2].trim() };
}

export const KIND_NAMES = {
    mcq: "MCQ quiz",
    paper: "Question paper",
    flashcards: "Flashcards",
    revision: "Revision sheet",
};

export const KIND_TAGS = { mcq: "MCQ", paper: "Paper", flashcards: "Cards", revision: "Sheet" };
