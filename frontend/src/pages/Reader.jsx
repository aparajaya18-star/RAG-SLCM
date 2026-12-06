import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import { documentFileUrl } from "../api";
import { useApp } from "../AppContext";

function Reader() {
    const { documentId } = useParams();
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const { documents, loading } = useApp();

    const doc = documents.find((d) => d.document_id === documentId);
    const page = Number(searchParams.get("page")) || 0;

    if (!doc) {
        return (
            <div className="page">
                <p className="muted">{loading ? "Loading..." : "Document not found."}</p>
                <Link to="/library" className="btn">Back to Library</Link>
            </div>
        );
    }

    return (
        <div className="reader">
            <header className="reader-header">
                <div>
                    <h2>{doc.filename}</h2>
                    <span className="muted small">
                        {doc.pages} pages{page ? ` · opened at page ${page}` : ""}
                    </span>
                </div>
                <div className="toolbar">
                    <a className="btn btn-ghost" href={documentFileUrl(documentId)} target="_blank" rel="noreferrer">
                        Open in new tab
                    </a>
                    <button className="btn" onClick={() => navigate(-1)}>Back</button>
                </div>
            </header>
            <iframe
                key={`${documentId}-${page}`}
                className="reader-frame"
                title={doc.filename}
                src={documentFileUrl(documentId, page)}
            />
        </div>
    );
}

export default Reader;