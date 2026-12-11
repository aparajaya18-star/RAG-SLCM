import { APP_NAME } from "../brand";
import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import {
    askInSession,
    createSession,
    deleteSession,
    errorMessage,
    getSession,
    moveDocument,
} from "../api";
import { useApp } from "../AppContext";
import { splitReveal } from "../utils";
import Rich from "../components/Rich";
import Sources from "../components/Sources";
import UploadBox from "../components/UploadBox";
import UsageNote from "../components/UsageNote";

const MODES = [
    ["", "General"],
    ["Tutor", "Tutor: simple explanations and worked examples"],
    ["Socratic", "Socratic: one guiding question at a time"],
];
const LEVELS = ["Beginner", "Intermediate", "Advanced"];

function AssistantBubble({ content }) {
    const { body, kind, reveal } = splitReveal(content);

    return (
        <div className="bubble markdown">
            <Rich>{body}</Rich>
            {reveal && (
                <details className="reveal">
                    <summary>{kind === "hint" ? "Show hint" : "Show answer"}</summary>
                    <Rich>{reveal}</Rich>
                </details>
            )}
        </div>
    );
}

function Chat() {
    const { sessionId } = useParams();
    const location = useLocation();
    const navigate = useNavigate();
    const { documents, sessions, subjects, usage, refreshSessions, refreshDocuments } = useApp();

    const [messages, setMessages] = useState([]);
    const [question, setQuestion] = useState("");
    const [mode, setMode] = useState("");
    const [level, setLevel] = useState("Intermediate");
    const [selectedIds, setSelectedIds] = useState(location.state?.documentIds ?? null);
    const [asking, setAsking] = useState(false);
    const [error, setError] = useState("");
    const skipLoad = useRef(null);
    const bottomRef = useRef(null);

    const currentSession = sessions.find((s) => s.session_id === sessionId);
    const subjectId = sessionId
        ? (currentSession?.subject_id ?? null)
        : (location.state?.subjectId ?? null);
    const subject = subjects.find((s) => s.subject_id === subjectId);

    const available = subjectId
        ? documents.filter((doc) => doc.subject_id === subjectId)
        : documents;
    const defaults = subjectId ? available : available.filter((doc) => !doc.subject_id);
    const activeIds = selectedIds ?? defaults.map((doc) => doc.document_id);
    const title = currentSession?.title ?? "New chat";
    const outOfMessages = usage?.remaining === 0;

    useEffect(() => {
        if (!sessionId) {
            setMessages([]);
            return;
        }
        if (skipLoad.current === sessionId) {
            skipLoad.current = null;
            return;
        }

        setSelectedIds(null);
        let cancelled = false;

        getSession(sessionId)
            .then((data) => {
                if (!cancelled) setMessages(data.messages);
            })
            .catch((err) => {
                if (!cancelled) setError(errorMessage(err, "Could not load this chat."));
            });

        return () => {
            cancelled = true;
        };
    }, [sessionId]);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, asking]);

    function toggle(documentId) {
        setSelectedIds(
            activeIds.includes(documentId)
                ? activeIds.filter((id) => id !== documentId)
                : [...activeIds, documentId]
        );
    }

    async function handleUploaded(result) {
        try {
            if (subjectId) {
                await moveDocument(result.document_id, subjectId);
                await refreshDocuments();
            }
            setSelectedIds([...activeIds, result.document_id]);
        } catch (err) {
            setError(errorMessage(err, "Could not add the document to this subject."));
        }
    }

    async function handleSend(event) {
        event.preventDefault();

        const text = question.trim();
        if (!text || asking || outOfMessages) return;

        if (activeIds.length === 0) {
            setError("Select at least one document first.");
            return;
        }

        setError("");
        setQuestion("");
        setAsking(true);
        setMessages((previous) => [...previous, { role: "user", content: text }]);

        let createdId = null;

        try {
            let id = sessionId;

            if (!id) {
                const created = await createSession(subjectId ? { subject_id: subjectId } : {});
                id = created.session_id;
                createdId = id;
            }

            const result = await askInSession(id, text, activeIds, mode || undefined, mode ? level : undefined);

            setMessages((previous) => [
                ...previous,
                { role: "assistant", content: result.answer, sources: result.sources },
            ]);
            await refreshSessions();

            if (!sessionId) {
                skipLoad.current = id;
                navigate(`/ask/${id}`, { replace: true });
            }
        } catch (err) {
            if (createdId) deleteSession(createdId).catch(() => {});
            setMessages((previous) => previous.slice(0, -1));
            setQuestion(text);
            setError(errorMessage(err, "Could not generate an answer."));
        } finally {
            setAsking(false);
        }
    }

    return (
        <div className="chat">
            <section className="chat-main">
                <header className="chat-header">
                    <h2>{title}</h2>
                    <div className="toolbar">
                        {subject && <span className="tag tag-dark">{subject.name}</span>}
                        <button
                            className="btn btn-ghost"
                            onClick={() => navigate("/ask", { state: subjectId ? { subjectId } : null })}
                            disabled={asking}
                        >
                            + New chat
                        </button>
                    </div>
                </header>

                <div className="messages">
                    {messages.length === 0 && !asking && (
                        <div className="welcome">
                            <span className="tag tag-dark">{subject ? subject.name : "ASK AI"}</span>
                            <h2>What are we studying today?</h2>
                            <p className="muted">
                                Ask about your selected materials. Answers cite the exact passages they came from.
                            </p>
                            {available.length === 0 && (
                                <Link to={subject ? `/subjects/${subjectId}` : "/library"} className="btn">
                                    {subject ? "Add materials to this subject" : "Upload a PDF first"}
                                </Link>
                            )}
                        </div>
                    )}

                    {messages.map((message, index) => (
                        <div key={index} className={`message ${message.role}`}>
                            <span className="cue">{message.role === "user" ? "YOU" : APP_NAME.toUpperCase()}</span>
                            {message.role === "user" ? (
                                <div className="bubble">{message.content}</div>
                            ) : (
                                <>
                                    <AssistantBubble content={message.content} />
                                    <Sources sources={message.sources} />
                                </>
                            )}
                        </div>
                    ))}

                    {asking && (
                        <div className="message">
                            <div className="bubble thinking">Searching your materials...</div>
                        </div>
                    )}

                    <div ref={bottomRef} />
                </div>

                <form className="composer" onSubmit={handleSend}>
                    {error && <p className="field-error">{error}</p>}
                    <UsageNote />
                    <div className="composer-options">
                        <select className="select" value={mode} onChange={(event) => setMode(event.target.value)} disabled={asking}>
                            {MODES.map(([value, label]) => (
                                <option key={value} value={value}>{label}</option>
                            ))}
                        </select>
                        {mode && (
                            <select className="select" value={level} onChange={(event) => setLevel(event.target.value)} disabled={asking}>
                                {LEVELS.map((name) => (
                                    <option key={name} value={name}>{name}</option>
                                ))}
                            </select>
                        )}
                    </div>
                    <div className="composer-row">
                        <textarea
                            value={question}
                            onChange={(event) => setQuestion(event.target.value)}
                            onKeyDown={(event) => {
                                if (event.key === "Enter" && !event.shiftKey) handleSend(event);
                            }}
                            placeholder="Ask anything about your materials..."
                            rows={2}
                            disabled={asking}
                        />
                        <button
                            className="btn btn-primary"
                            type="submit"
                            disabled={asking || outOfMessages || !question.trim()}
                        >
                            Send
                        </button>
                    </div>
                    <span className="muted small">
                        {activeIds.length} of {available.length} documents selected · Enter to send
                    </span>
                </form>
            </section>

            <aside className="chat-panel">
                <h3>Materials</h3>
                {subject && <p className="muted small">Only {subject.name} documents are searched.</p>}
                <UploadBox compact onUploaded={handleUploaded} />
                {available.length === 0 ? (
                    <p className="muted small">No documents yet.</p>
                ) : (
                    available.map((doc) => {
                        const selected = activeIds.includes(doc.document_id);

                        return (
                            <label
                                key={doc.document_id}
                                className={`material ${selected ? "selected" : ""}`}
                            >
                                <input
                                    type="checkbox"
                                    checked={selected}
                                    onChange={() => toggle(doc.document_id)}
                                />
                                <span>{doc.filename}</span>
                            </label>
                        );
                    })
                )}
            </aside>
        </div>
    );
}

export default Chat;