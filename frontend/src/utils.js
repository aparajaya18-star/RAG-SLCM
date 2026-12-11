export function formatDate(value) {
    const date = new Date(value.endsWith("Z") ? value : `${value}Z`);
    return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

const REVEAL = /\n*:::(hint|answer)\n([\s\S]*?)\n:::/;

const META = /\n*:::meta\n[\s\S]*?\n:::/g;

export function splitReveal(content) {
    const text = content.replace(META, "");
    const match = text.match(REVEAL);
    if (!match) return { body: text.trim(), kind: null, reveal: "" };
    return { body: text.replace(REVEAL, "").trim(), kind: match[1], reveal: match[2].trim() };
}

export const KIND_NAMES = {
    mcq: "MCQ quiz",
    paper: "Question paper",
    flashcards: "Flashcards",
    revision: "Revision sheet",
    map: "Concept map",
};

export const KIND_TAGS = { mcq: "MCQ", paper: "Paper", flashcards: "Cards", revision: "Sheet", map: "Map" };
