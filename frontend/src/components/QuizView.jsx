import { useState } from "react";

import { errorMessage, submitAttempt } from "../api";
import { useAttempts } from "../useAttempts";
import { formatDate } from "../utils";
import Rich from "./Rich";
import SourceLinks from "./SourceLinks";
import Sources from "./Sources";

function QuizView({ assessmentId, content }) {
    const [answers, setAnswers] = useState({});
    const [result, setResult] = useState(null);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");
    const [attempts, refreshAttempts] = useAttempts(assessmentId);

    const questions = content.questions;
    const submitted = result !== null;
    const answered = Object.keys(answers).length;

    async function handleSubmit() {
        setSaving(true);
        setError("");

        try {
            const saved = await submitAttempt(assessmentId, {
                answers: questions.map((_, index) => answers[index] ?? null),
            });
            setResult(saved);
            refreshAttempts();
        } catch (err) {
            setError(errorMessage(err, "Could not save your attempt."));
        } finally {
            setSaving(false);
        }
    }

    function retake() {
        setAnswers({});
        setResult(null);
    }

    return (
        <div className="quiz">
            {submitted && (
                <div className="card score">
                    <div>
                        <h2>
                            {result.score} / {result.total}
                        </h2>
                        <p>Saved. Check the explanations, then retake when you're ready.</p>
                    </div>
                    <button className="btn" onClick={retake}>Retake</button>
                </div>
            )}

            {questions.map((q, i) => (
                <article className="card question" key={i}>
                    <h3>
                        {i + 1}. <Rich inline>{q.question}</Rich>
                    </h3>
                    <div className="options">
                        {q.options.map((option, j) => {
                            let state = "";

                            if (submitted) {
                                if (j === q.correct_index) state = "correct";
                                else if (answers[i] === j) state = "wrong";
                            } else if (answers[i] === j) {
                                state = "picked";
                            }

                            return (
                                <label key={j} className={`option ${state}`}>
                                    <input
                                        type="radio"
                                        name={`q${i}`}
                                        checked={answers[i] === j}
                                        disabled={submitted}
                                        onChange={() => setAnswers({ ...answers, [i]: j })}
                                    />
                                    <span className="letter">{String.fromCharCode(65 + j)}</span>
                                    <span><Rich inline>{option}</Rich></span>
                                </label>
                            );
                        })}
                    </div>
                    {submitted && (
                        <div className="explanation">
                            <p><Rich inline>{q.explanation}</Rich></p>
                            <SourceLinks ids={q.source_ids} sources={content.sources} />
                        </div>
                    )}
                </article>
            ))}

            {!submitted && (
                <div className="quiz-actions">
                    <button className="btn btn-primary" onClick={handleSubmit} disabled={answered === 0 || saving}>
                        {saving ? "Saving..." : "Check answers"}
                    </button>
                    <span className="muted small">
                        {answered} of {questions.length} answered
                    </span>
                </div>
            )}

            {error && <p className="field-error">{error}</p>}

            {submitted && <Sources sources={content.sources} />}

            {attempts.length > 0 && (
                <section className="stack">
                    <h2 className="section-title">Your attempts</h2>
                    {attempts.map((attempt) => (
                        <div className="attempt-row" key={attempt.attempt_id} style={{ alignSelf: "stretch" }}>
                            <strong>
                                {attempt.score} / {attempt.total}
                            </strong>
                            <span className="muted small">{formatDate(attempt.created_at)}</span>
                        </div>
                    ))}
                </section>
            )}
        </div>
    );
}

export default QuizView;