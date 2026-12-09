const filler = new Set(("a an the of and for or about on in to at by from my me i us our all some these those this that please can could would you your give tell show make create write explain describe summarize generate provide help want need what is are how does do as with using based following topic topics mind map concept quiz flashcards").split(" "));

export function chatTitle(chat) {
    if (chat?.title) return chat.title;
    const prompt = chat?.messages?.[0]?.content || "";
    if (!prompt) return "New chat";
    const mode = chat.messages.find(message => message.role === "assistant")?.mode || chat.mode;
    const suffix = /\bmind map\b/i.test(prompt) ? "mind map" : ({
        Quiz:"quiz", Flashcards:"flashcards", "Concept map":"concept map",
        "Mock exam":"exam", "Revision sheet":"revision", Socratic:"discussion"
    })[mode] || "";
    const words = prompt.match(/[\p{L}\p{N}]+(?:[-’'][\p{L}\p{N}]+)*/gu) || [];
    const keywords = words.filter(word => !filler.has(word.toLowerCase()) && !suffix.split(" ").includes(word.toLowerCase()));
    const topic = keywords.slice(0, suffix.includes(" ") ? 2 : suffix ? 3 : 4);
    const title = [...topic, suffix].filter(Boolean).join(" ") || words.slice(0,4).join(" ") || "Study chat";
    return title.charAt(0).toUpperCase() + title.slice(1);
}

export function distinctTitle(chat, used) {
    const base = chatTitle(chat);
    let title = base;
    for (let n = 2; used.has(title.toLowerCase()); n++) {
        title = base.split(" ").slice(0, 3).join(" ") + " " + n;
    }
    return title;
}
