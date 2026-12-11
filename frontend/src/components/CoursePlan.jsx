import { useEffect, useRef, useState } from "react";

import {
    deletePlanItem,
    deleteSubjectPlan,
    errorMessage,
    getPlan,
    planPdfUrl,
    savePlan,
    togglePlanItem,
    uploadPlan,
} from "../api";

function CoursePlan({ subjectId }) {
    const inputRef = useRef(null);
    const [plan, setPlan] = useState({ items: [], has_pdf: false });
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    useEffect(() => {
        getPlan(subjectId)
            .then(setPlan)
            .catch(() => setError("Could not load the course plan."));
    }, [subjectId]);

    const total = plan.items.length;
    const done = plan.items.filter((item) => item.done).length;

    async function upload(file) {
        if (!file || busy) return;

        setBusy(true);
        setError("");

        try {
            const lines = await uploadPlan(subjectId, file);
            setPlan(await savePlan(subjectId, lines));
        } catch (err) {
            setError(errorMessage(err, "Could not read the course plan."));
        } finally {
            setBusy(false);
            if (inputRef.current) inputRef.current.value = "";
        }
    }

    async function toggle(item) {
        setPlan((current) => ({
            ...current,
            items: current.items.map((entry) =>
                entry.item_id === item.item_id ? { ...entry, done: !entry.done } : entry
            ),
        }));

        try {
            await togglePlanItem(subjectId, item.item_id, !item.done);
        } catch (err) {
            setError(errorMessage(err, "Could not update the plan."));
            getPlan(subjectId).then(setPlan).catch(() => {});
        }
    }

    async function removeItem(item) {
        setPlan((current) => ({ ...current, items: current.items.filter((entry) => entry.item_id !== item.item_id) }));

        try {
            await deletePlanItem(subjectId, item.item_id);
        } catch (err) {
            setError(errorMessage(err, "Could not remove that topic."));
            getPlan(subjectId).then(setPlan).catch(() => {});
        }
    }

    async function remove() {
        try {
            setPlan(await deleteSubjectPlan(subjectId));
        } catch (err) {
            setError(errorMessage(err, "Could not remove the plan."));
        }
    }

    return (
        <section className="stack">
            <h2 className="section-title">Course plan{total > 0 && ` (${done}/${total})`}</h2>
            {total === 0 ? (
                <p className="muted">Upload your syllabus or course plan to get a checklist.</p>
            ) : (
                <div className="plan-list">
                    {plan.items.map((item) => (
                        <div key={item.item_id} className="plan-row">
                            <label className={`material ${item.done ? "selected done" : ""}`}>
                                <input type="checkbox" checked={item.done} onChange={() => toggle(item)} />
                                <span>{item.text}</span>
                            </label>
                            <button className="plan-remove" onClick={() => removeItem(item)} aria-label={`Remove ${item.text}`}>
                                Remove
                            </button>
                        </div>
                    ))}
                </div>
            )}
            {error && <p className="field-error">{error}</p>}
            <div className="toolbar">
                <label className="btn">
                    {busy ? "Reading plan..." : total > 0 ? "Replace plan" : "Upload course plan"}
                    <input
                        ref={inputRef}
                        type="file"
                        accept=".pdf,application/pdf"
                        onChange={(event) => upload(event.target.files[0])}
                        hidden
                    />
                </label>
                {plan.has_pdf && (
                    <a className="btn btn-ghost" href={planPdfUrl(subjectId)} target="_blank" rel="noreferrer">
                        View PDF
                    </a>
                )}
                {total > 0 && (
                    <button className="btn btn-ghost" onClick={remove}>
                        Remove
                    </button>
                )}
            </div>
        </section>
    );
}

export default CoursePlan;