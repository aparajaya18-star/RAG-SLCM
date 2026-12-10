export function formatDate(value) {
    const date = new Date(value.endsWith("Z") ? value : `${value}Z`);
    return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export const KIND_NAMES = {
    mcq: "MCQ quiz",
    paper: "Question paper",
    flashcards: "Flashcards",
    revision: "Revision sheet",
};

export const KIND_TAGS = { mcq: "MCQ", paper: "Paper", flashcards: "Cards", revision: "Sheet" };
