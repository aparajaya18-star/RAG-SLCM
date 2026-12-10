import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { errorMessage, getAssessments, getSessions, moveDocument } from "../api";
import { useApp } from "../AppContext";
import CoursePlan from "../components/CoursePlan";
import UploadBox from "../components/UploadBox";
import { formatDate, KIND_TAGS } from "../utils";

function SubjectDetail() {
    const { subjectId } = useParams();
    const navigate = useNavigate();
    const { subjects, documents, loading, refreshDocuments, refreshSubjects } = useApp();
    const [sessions, setSessions] = useState([]);
    const [assessments, setAssessments] = useState([]);
    const [error, setError] = useState("");

    const subject = subjects.find((s) => s.subject_id === subjectId);
    const subjectDocs = documents.filter((doc) => doc.subject_id === subjectId);
    const libraryDocs = documents.filter((doc) => !doc.subject_id);

    useEffect(() => {
        Promise.all([getSessions(subjectId), getAssessments({ subject_id: subjectId })])
            .then(([sessionList, assessmentList]) => {
                setSessions(sessionList);
                setAssessments(assessmentList);
            })
            .catch(() => setError("Could not load this subject's activity."));
    }, [subjectId]);

    async function assign(documentId, target) {
        setError("");

        try {
            await moveDocument(documentId, target);
            await Promise.all([refreshDocuments(), refreshSubjects()]);
        } catch (err) {
            setError(errorMessage(err, "Could not update the document."));
        }
    }

    if (!subject) {
        return (
            <div className="page">
                <p className="muted">{loading ? "Loading..." : "Subject not found."}</p>
                <Link to="/subjects" className="btn">Back to subjects</Link>
            </div>
        );
    }

    return (
        <div className="page">
            <header className="page-header split">
                <div className="stack">
                    <Link to="/subjects" className="muted small">← Subjects</Link>
                    <h1>{subject.name}</h1>
                    {subject.code && <span className="tag">{subject.code}</span>}
                    {subject.description && <p>{subject.description}</p>}
                </div>
                <div className="toolbar">
                    <button className="btn btn-accent" onClick={() => navigate("/ask", { state: { subjectId } })}>
                        Ask AI
                    </button>
                    <button className="btn btn-primary" onClick={() => navigate("/practice", { state: { subjectId } })}>
                        Create practice
                    </button>
                </div>
            </header>

            {error && <p className="field-error">{error}</p>}

            <section className="stack">
                <h2 className="section-title">Materials ({subjectDocs.length})</h2>
                {subjectDocs.length > 0 && (
                    <div className="list">
                        {subjectDocs.map((doc) => (
                            <div className="list-item" key={doc.document_id}>
                                <span>
                                    <span className="tag">{doc.document_type === "pyq" ? "PYQ" : "PDF"}</span> {doc.filename}
                                </span>
                                <button className="btn btn-ghost" onClick={() => assign(doc.document_id, null)}>
                                    Remove from subject
                                </button>
                            </div>
                        ))}
                    </div>
                )}
                <UploadBox allowPyq onUploaded={(result) => assign(result.document_id, subjectId)} />
                {libraryDocs.length > 0 && (
                    <details className="sources">
                        <summary>Add from library ({libraryDocs.length})</summary>
                        {libraryDocs.map((doc) => (
                            <div className="source row" key={doc.document_id}>
                                <span>{doc.filename}</span>
                                <button className="btn" onClick={() => assign(doc.document_id, subjectId)}>
                                    Add
                                </button>
                            </div>
                        ))}
                    </details>
                )}
            </section>

            <CoursePlan subjectId={subjectId} />
            
            <section className="stack">
                <h2 className="section-title">Chats ({sessions.length})</h2>
                {sessions.length === 0 ? (
                    <p className="muted">No chats in this subject yet.</p>
                ) : (
                    <div className="list">
                        {sessions.map((session) => (
                            <Link key={session.session_id} to={`/ask/${session.session_id}`} className="list-item">
                                <strong>{session.title}</strong>
                                <span className="muted small">
                                    {item.best_percent !== null && `best ${item.best_percent}% · `}
                                    {formatDate(item.created_at)}
                                </span>
                            </Link>
                        ))}
                    </div>
                )}
            </section>

            <section className="stack">
                <h2 className="section-title">Practice ({assessments.length})</h2>
                {assessments.length === 0 ? (
                    <p className="muted">No practice sets in this subject yet.</p>
                ) : (
                    <div className="list">
                        {assessments.map((item) => (
                            <Link key={item.assessment_id} to={`/practice/${item.assessment_id}`} className="list-item">
                                <span>
                                    <span className="tag">{(KIND_TAGS[item.kind] ?? "Set").toUpperCase()}</span>{" "}
                                    <strong>{item.title}</strong>
                                </span>
                                <span className="muted small">{formatDate(item.created_at)}</span>
                            </Link>
                        ))}
                    </div>
                )}
            </section>
        </div>
    );
}

export default SubjectDetail;