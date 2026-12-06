import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { createSubject, deleteSubject, errorMessage } from "../api";
import { useApp } from "../AppContext";

function Subjects() {
    const navigate = useNavigate();
    const { subjects, loading, refreshSubjects, refreshDocuments, refreshSessions } = useApp();
    const [name, setName] = useState("");
    const [code, setCode] = useState("");
    const [description, setDescription] = useState("");
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    async function handleCreate(event) {
        event.preventDefault();
        if (!name.trim() || busy) return;

        setBusy(true);
        setError("");

        try {
            const subject = await createSubject({
                name: name.trim(),
                code: code.trim() || null,
                description: description.trim() || null,
            });
            await refreshSubjects();
            navigate(`/subjects/${subject.subject_id}`);
        } catch (err) {
            setError(errorMessage(err, "Could not create the subject."));
            setBusy(false);
        }
    }

    async function handleDelete(subject) {
        if (busy) return;
        if (!window.confirm(`Delete "${subject.name}"? Its documents and chats stay in your library.`)) return;

        setBusy(true);
        setError("");

        try {
            await deleteSubject(subject.subject_id);
            await Promise.all([refreshSubjects(), refreshDocuments(), refreshSessions()]);
        } catch (err) {
            setError(errorMessage(err, "Could not delete the subject."));
        } finally {
            setBusy(false);
        }
    }

    return (
        <div className="page">
            <header className="page-header">
                <h1>My Subjects</h1>
                <p>A subject keeps its materials, chats and practice together. Only the name is required.</p>
            </header>

            <form className="card form" onSubmit={handleCreate}>
                <div className="field-row">
                    <label className="field">
                        <span>Name</span>
                        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Data Structures" />
                    </label>
                    <label className="field">
                        <span>Course code (optional)</span>
                        <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="CSE 2101" />
                    </label>
                </div>
                <label className="field">
                    <span>Description (optional)</span>
                    <input value={description} onChange={(e) => setDescription(e.target.value)} />
                </label>
                {error && <p className="field-error">{error}</p>}
                <button className="btn btn-primary" type="submit" disabled={!name.trim() || busy}>
                    Create subject
                </button>
            </form>

            {loading ? (
                <p className="muted">Loading...</p>
            ) : subjects.length === 0 ? (
                <div className="empty">
                    <strong>No subjects yet</strong>
                    <p className="muted">Create one above, or keep studying standalone.</p>
                </div>
            ) : (
                <div className="doc-grid">
                    {subjects.map((subject) => (
                        <article className="card doc-card" key={subject.subject_id}>
                            {subject.code && <span className="tag">{subject.code}</span>}
                            <h3 className="subject-name">{subject.name}</h3>
                            {subject.description && <p className="muted small">{subject.description}</p>}
                            <p className="muted small">{subject.document_count} documents</p>
                            <div className="actions">
                                <Link to={`/subjects/${subject.subject_id}`} className="btn">Open</Link>
                                <button
                                    className="btn btn-ghost"
                                    onClick={() => handleDelete(subject)}
                                    disabled={busy}
                                >
                                    Delete
                                </button>
                            </div>
                        </article>
                    ))}
                </div>
            )}
        </div>
    );
}

export default Subjects;