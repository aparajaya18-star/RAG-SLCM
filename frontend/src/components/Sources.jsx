import { Link } from "react-router-dom";

function Sources({ sources }) {
    if (!sources?.length) return null;

    return (
        <details className="sources">
            <summary>Sources · {sources.length}</summary>
            {sources.map((source) => (
                <div className="source" key={source.id}>
                    <div className="source-head">
                        <span className="tag">{source.id}</span>
                        <strong>{source.filename}</strong>
                        <span className="muted">page {source.page}</span>
                        <Link className="page-link" to={`/read/${source.document_id}?page=${source.page}`}>
                            Open page →
                        </Link>
                    </div>
                    {source.excerpt && <p>{source.excerpt}</p>}
                </div>
            ))}
        </details>
    );
}

export default Sources;