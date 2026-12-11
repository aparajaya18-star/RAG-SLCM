import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { deleteAssessment, errorMessage, getAssessment, moveAssessment } from "../api";
import { useApp } from "../AppContext";
import ConceptMapView from "../components/ConceptMapView";
import FlashcardsView from "../components/FlashcardsView";
import PaperView from "../components/PaperView";
import QuizView from "../components/QuizView";
import SheetView from "../components/SheetView";
import { formatDate, KIND_NAMES } from "../utils";

function Assessment() {
    const { assessmentId } = useParams();
    const navigate = useNavigate();
    const { subjects } = useApp();
    const [assessment, setAssessment] = useState(null);
    const [error, setError] = useState("");

    useEffect(() => {
        getAssessment(assessmentId)
            .then(setAssessment)
            .catch((err) => setError(errorMessage(err, "Could not load this practice set.")));
    }, [assessmentId]);

    async function handleMove(event) {
        try {
            const updated = await moveAssessment(assessmentId, event.target.value || null);
            setAssessment((previous) => ({ ...previous, subject_id: updated.subject_id }));
        } catch (err) {
            setError(errorMessage(err, "Could not move this practice set."));
        }
    }

    async function handleDelete() {
        if (!window.confirm("Delete this practice set?")) return;

        try {
            await deleteAssessment(assessmentId);
            navigate("/practice");
        } catch (err) {
            setError(errorMessage(err, "Could not delete this practice set."));
        }
    }

    if (!assessment) {
        return (
            <div className="page">
                {error ? <p className="field-error">{error}</p> : <p className="muted">Loading...</p>}
                <Link to="/practice" className="btn">Back to Practice</Link>
            </div>
        );
    }

    return (
        <div className="page">
            <header className="page-header split">
                <div className="stack">
                    <Link to="/practice" className="muted small no-print">← Practice</Link>
                    <h1>{assessment.title}</h1>
                    <p>
                        {KIND_NAMES[assessment.kind] ?? "Practice set"} · {formatDate(assessment.created_at)}
                    </p>
                </div>
                <div className="toolbar no-print">
                    <select className="select" value={assessment.subject_id ?? ""} onChange={handleMove}>
                        <option value="">No subject</option>
                        {subjects.map((s) => (
                            <option key={s.subject_id} value={s.subject_id}>{s.name}</option>
                        ))}
                    </select>
                    <button className="btn btn-ghost" onClick={handleDelete}>Delete</button>
                </div>
            </header>

            {error && <p className="field-error">{error}</p>}

            {assessment.kind === "mcq" && (
                <QuizView assessmentId={assessment.assessment_id} content={assessment.content} />
            )}
            {assessment.kind === "paper" && <PaperView assessment={assessment} />}
            {assessment.kind === "flashcards" && (
                <FlashcardsView assessmentId={assessment.assessment_id} content={assessment.content} />
            )}
            {assessment.kind === "revision" && <SheetView content={assessment.content} />}
            {assessment.kind === "map" && <ConceptMapView content={assessment.content} />}
        </div>
    );
}

export default Assessment;