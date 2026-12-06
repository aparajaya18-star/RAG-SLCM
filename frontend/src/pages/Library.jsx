import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { deleteDocument, errorMessage, setDocumentType } from "../api";
import { useApp } from "../AppContext";
import UploadBox from "../components/UploadBox";

function Library() {
    const navigate = useNavigate();
    const { documents, loading, refreshDocuments } = useApp();
    const [busyId, setBusyId] = useState(null);
    const [error, setError] = useState("");

    async function run(documentId, action, fallback) {
        if (busyId) return;

        setBusyId(documentId);
        setError("");

        try {
            await action();
            await refreshDocuments();
        } catch (err) {
            setError(errorMessage(err, fallback));
        } finally {
            setBusyId(null);
        }
    }

    function handleDelete(documentId) {
        if (!window.confirm("Delete this document and its stored passages?")) return;
        run(documentId, () => deleteDocument(documentId), "Could not delete document.");
    }

    function handleType(doc) {
        const next = doc.document_type === "pyq" ? "material" : "pyq";
        run(doc.document_id, () => setDocumentType(doc.document_id, next), "Could not update document.");
    }

    return (
        <div className="page">
            <header className="page-header">
                <h1>Library</h1>
                <p>Upload study material once, then ask questions and build practice from it.</p>
            </header>

            <UploadBox allowPyq />

            {error && <p className="field-error">{error}</p>}

            <h2 className="section-title">Your documents ({documents.length})</h2>

            {loading ? (
                <p className="muted">Loading...</p>
            ) : documents.length === 0 ? (
                <div className="empty">
                    <strong>Your library is empty</strong>
                    <p className="muted">Upload a PDF above to get started.</p>
                </div>
            ) : (
                <div className="doc-grid">
                    {documents.map((doc) => (
                        <article className="card doc-card" key={doc.document_id}>
                            <span className="tag">{doc.document_type === "pyq" ? "PYQ" : "PDF"}</span>
                            <h3>{doc.filename}</h3>
                            <p className="muted small">
                                {doc.pages} pages · {doc.chunks} passages
                            </p>
                            <div className="actions">
                                <button className="btn btn-primary" onClick={() => navigate(`/read/${doc.document_id}`)}>
                                    Read
                                </button>
                                <button
                                    className="btn"
                                    onClick={() => navigate("/ask", { state: { documentIds: [doc.document_id] } })}
                                >
                                    Ask about this
                                </button>
                                <button className="btn btn-ghost" onClick={() => handleType(doc)} disabled={busyId !== null}>
                                    {doc.document_type === "pyq" ? "Mark as material" : "Mark as past paper"}
                                </button>
                                <button
                                    className="btn btn-ghost"
                                    onClick={() => handleDelete(doc.document_id)}
                                    disabled={busyId !== null}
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

export default Library;