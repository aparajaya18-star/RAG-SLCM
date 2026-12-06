import { Link } from "react-router-dom";

function SourceLinks({ ids, sources }) {
    const linked = ids.map((id) => sources.find((s) => s.id === id)).filter(Boolean);

    if (linked.length === 0) return null;

    return (
        <p className="source-links small">
            Revise:
            {linked.map((source) => (
                <Link key={source.id} className="page-link" to={`/read/${source.document_id}?page=${source.page}`}>
                    {source.filename} · p.{source.page}
                </Link>
            ))}
        </p>
    );
}

export default SourceLinks;