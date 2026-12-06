import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { errorMessage, submitAttempt } from "../api";
import { useAttempts } from "../useAttempts";
import { formatDate } from "../utils";
import SourceLinks from "./SourceLinks";
import Sources from "./Sources";

function loadDraft(key) {
    try {
        return JSON.parse(localStorage.getItem(key)) ?? {};
    } catch {
        return {};
    }
}

function saveDraft(key, value) {
    try {
        if (value === null) localStorage.removeItem(key);
        else localStorage.setItem(key, JSON.stringify(value));
    } catch {
        return;
    }
}

function feedbackClass(item) {
    if (item.marks >= item.max) return "feedback";
    return item.marks === 0 ? "feedback none" : "feedback partial";
}

function PaperView({ assessment }) {
    const { assessment_id: id, config, content } = assessment;
    const draftKey = `draft-${id}`;

    const [showKey, setShowKey] = useState(false);
    const [answering, setAnswering] = useState(false);
    const [written, setWritten] = useState(() => loadDraft(draftKey));
    const [viewing, setViewing] = useState(null);
    const [marking, setMarking] = useState(false);
    const [error, setError] = useState("");
    const [attempts, refreshAttempts] = useAttempts(id);

    const locked = viewing !== null;
    const answers = locked ? viewing.data.written : written;
    const feedback = locked ? viewing.data.feedback : null;
    const hasAnswer = Object.values(written).some((text) => text.trim());

    function updateAnswer(number, value) {
        const next = { ...written, [number]: value };
        setWritten(next);
        saveDraft(draftKey, next);
    }

    async function handleSubmit() {
        setMarking(true);
        setError("");

        try {
            const saved = await submitAttempt(id, { written });
            setViewing(saved);
            setWritten({});
            saveDraft(draftKey, null);
            refreshAttempts();
        } catch (err) {
            setError(errorMessage(err, "Marking failed. Your answers are still here, try again."));
        } finally {
            setMarking(false);
        }
    }

    function openAttempt(attempt) {
        setViewing(attempt);
        setAnswering(true);
    }

    return (
        <div className="paper">
            <div className="card paper-meta">
                <span>
                    <strong>{config.total_marks}</strong> marks
                </span>
                <span>
                    <strong>{config.duration_minutes}</strong> minutes
                </span>
                <span className="tag">{config.difficulty}</span>
                {config.grounded_in_pyq && <span className="tag tag-dark">PYQ style</span>}
                <div className="toolbar no-print">
                    <button
                        className={answering ? "btn" : "btn btn-primary"}
                        onClick={() => {
                            setAnswering(!answering);
                            setViewing(null);
                        }}
                    >
                        {answering ? "Read only" : "Answer this paper"}
                    </button>
                    <button className="btn btn-ghost" onClick={() => setShowKey(!showKey)}>
                        {showKey ? "Hide answer key" : "Show answer key"}
                    </button>
                    <button className="btn btn-ghost" onClick={() => window.print()}>Print</button>
                </div>
            </div>

            {locked && (
                <div className="card score">
                    <div>
                        <h2>
                            {viewing.score} / {viewing.total}
                        </h2>
                        <p>Marked against the answer key and saved. {formatDate(viewing.created_at)}</p>
                    </div>
                    <button className="btn" onClick={() => setViewing(null)}>New attempt</button>
                </div>
            )}

            {content.warnings?.length > 0 && (
                <p className="field-error no-print">{content.warnings.join(" ")}</p>
            )}

            {content.sections.map((section) => (
                <section className="card paper-section" key={section.title}>
                    <h2>{section.title}</h2>
                    {section.questions.map((q) => (
                        <div className="paper-question" key={q.number}>
                            <div className="paper-q-head">
                                <strong>Q{q.number}.</strong>
                                <span className="text">{q.question}</span>
                                <span className="marks">[{q.marks}]</span>
                            </div>

                            {answering && (
                                <>
                                    <textarea
                                        className="answer-box no-print"
                                        rows={4}
                                        value={answers[q.number] ?? ""}
                                        disabled={locked || marking}
                                        placeholder="Write your answer..."
                                        onChange={(event) => updateAnswer(q.number, event.target.value)}
                                    />
                                    {feedback?.[q.number] && (
                                        <div className={feedbackClass(feedback[q.number])}>
                                            <strong>
                                                {feedback[q.number].marks} / {feedback[q.number].max}
                                            </strong>
                                            <p>{feedback[q.number].comment}</p>
                                        </div>
                                    )}
                                </>
                            )}

                            {showKey && (
                                <div className="answer-key">
                                    <strong>Answer key</strong>
                                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{q.answer_key}</ReactMarkdown>
                                    <SourceLinks ids={q.source_ids} sources={content.sources} />
                                </div>
                            )}
                        </div>
                    ))}
                </section>
            ))}

            {answering && !locked && (
                <div className="quiz-actions no-print">
                    <button className="btn btn-primary" onClick={handleSubmit} disabled={!hasAnswer || marking}>
                        {marking ? "Marking... this can take a minute" : "Submit for marking"}
                    </button>
                    <span className="muted small">Your draft is saved on this device as you type.</span>
                </div>
            )}

            {error && <p className="field-error">{error}</p>}

            {showKey && <Sources sources={content.sources} />}

            {attempts.length > 0 && (
                <section className="stack no-print">
                    <h2 className="section-title">Your attempts</h2>
                    {attempts.map((attempt) => (
                        <div className="attempt-row" key={attempt.attempt_id} style={{ alignSelf: "stretch" }}>
                            <strong>
                                {attempt.score} / {attempt.total}
                            </strong>
                            <span className="muted small">{formatDate(attempt.created_at)}</span>
                            <button className="btn btn-ghost" onClick={() => openAttempt(attempt)}>
                                View feedback
                            </button>
                        </div>
                    ))}
                </section>
            )}
        </div>
    );
}

export default PaperView;