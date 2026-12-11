import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { createConceptMap, createFlashcards, createMcqs, createPaper, createRevision, errorMessage, getAssessments, readBlueprint } from "../api";
import { useApp } from "../AppContext";
import UsageNote from "../components/UsageNote";
import { formatDate, KIND_TAGS } from "../utils";

const DEFAULT_SECTIONS = [
    { title: "Section A: Short Answer", question_type: "short_answer", count: 5, marks_each: 2 },
    { title: "Section B: Long Answer", question_type: "long_answer", count: 4, marks_each: 5 },
];

const clamp = (value, low, high) => Math.min(high, Math.max(low, Number(value) || low));

const cleanSection = (section) => ({
    title: section.title.trim() || "Section",
    question_type: section.question_type,
    count: clamp(section.count, 1, 20),
    marks_each: clamp(section.marks_each, 1, 20),
});

function DocPicker({ docs, selectedIds, onToggle, empty }) {
    if (docs.length === 0) return <p className="muted small">{empty}</p>;

    return (
        <div className="material-list">
            {docs.map((doc) => {
                const selected = selectedIds.includes(doc.document_id);

                return (
                    <label key={doc.document_id} className={`material ${selected ? "selected" : ""}`}>
                        <input type="checkbox" checked={selected} onChange={() => onToggle(doc.document_id)} />
                        <span>{doc.filename}</span>
                    </label>
                );
            })}
        </div>
    );
}

function Practice() {
    const location = useLocation();
    const navigate = useNavigate();
    const { documents, subjects, usage } = useApp();

    const [kind, setKind] = useState("mcq");
    const [subjectId, setSubjectId] = useState(location.state?.subjectId ?? "");
    const [selectedIds, setSelectedIds] = useState(null);
    const [pyqIds, setPyqIds] = useState([]);
    const [topic, setTopic] = useState("");
    const [difficulty, setDifficulty] = useState("medium");
    const [count, setCount] = useState(10);
    const [cardCount, setCardCount] = useState(15);
    const [mapSize, setMapSize] = useState(14);
    const [examType, setExamType] = useState("mid_semester");
    const [totalMarks, setTotalMarks] = useState(50);
    const [duration, setDuration] = useState(90);
    const [custom, setCustom] = useState(false);
    const [sections, setSections] = useState(DEFAULT_SECTIONS);
    const [styleNote, setStyleNote] = useState("");
    const [reading, setReading] = useState(false);
    const [generating, setGenerating] = useState(false);
    const [error, setError] = useState("");
    const [history, setHistory] = useState([]);

    useEffect(() => {
        getAssessments().then(setHistory).catch(() => {});
    }, []);

    const subject = subjects.find((s) => s.subject_id === subjectId);
    const inScope = (doc) => !subjectId || doc.subject_id === subjectId;
    const materials = documents.filter((doc) => doc.document_type !== "pyq" && inScope(doc));
    const pyqs = documents.filter((doc) => doc.document_type === "pyq" && inScope(doc));
    const activeIds =
        selectedIds ?? materials.filter((doc) => !doc.subject_id).map((doc) => doc.document_id);
    const customTotal = sections.reduce(
        (sum, s) => sum + clamp(s.count, 1, 20) * clamp(s.marks_each, 1, 20),
        0
    );

    function chooseSubject(value) {
        setSubjectId(value);
        setSelectedIds(null);
        setPyqIds([]);
        setStyleNote("");
    }

    function toggle(list, setList, documentId) {
        setList(
            list.includes(documentId)
                ? list.filter((id) => id !== documentId)
                : [...list, documentId]
        );
    }

    function updateSection(index, field, value) {
        setSections(sections.map((s, i) => (i === index ? { ...s, [field]: value } : s)));
    }

    async function handleBlueprint() {
        if (pyqIds.length === 0 || reading) return;

        setReading(true);
        setError("");

        try {
            const result = await readBlueprint(pyqIds);
            setSections(result.sections);
            setCustom(true);
            if (result.duration_minutes) setDuration(result.duration_minutes);
            setStyleNote(result.notes || "");
        } catch (err) {
            setError(errorMessage(err, "Could not read the past papers."));
        } finally {
            setReading(false);
        }
    }

    async function handleGenerate(event) {
        event.preventDefault();
        if (generating) return;

        if (subjectId ? materials.length === 0 : activeIds.length === 0) {
            setError(subjectId ? "This subject has no study material yet." : "Select at least one document.");
            return;
        }

        const scope = {
            ...(subjectId ? { subject_id: subjectId } : { document_ids: activeIds }),
            topic: topic.trim() || null,
        };

        setGenerating(true);
        setError("");

        try {
            const result =
                kind === "mcq"
                    ? await createMcqs({ ...scope, count: clamp(count, 1, 30), difficulty })
                    : kind === "flashcards"
                      ? await createFlashcards({ ...scope, count: clamp(cardCount, 5, 40), difficulty })
                      : kind === "revision"
                        ? await createRevision(scope)
                        : kind === "map"
                          ? await createConceptMap({ ...scope, count: clamp(mapSize, 6, 25) })
                          : await createPaper({
                          ...scope,
                          exam_type: examType,
                          total_marks: clamp(custom ? customTotal : totalMarks, 20, 200),
                          duration_minutes: clamp(duration, 10, 300),
                          difficulty,
                          sections: custom ? sections.map(cleanSection) : null,
                          pyq_document_ids: pyqIds.length > 0 ? pyqIds : null,
                      });
            navigate(`/practice/${result.assessment_id}`);
        } catch (err) {
            setError(errorMessage(err, "Generation failed. Check your inputs and try again."));
            setGenerating(false);
        }
    }

    return (
        <div className="page">
            <header className="page-header">
                <h1>Practice</h1>
                <p>Generate a quiz, a question paper, flashcards, a revision sheet or a concept map from your own material.</p>
            </header>

            <form className="card form" onSubmit={handleGenerate}>
                <div className="segmented">
                    <button type="button" className={kind === "mcq" ? "active" : ""} onClick={() => setKind("mcq")}>
                        MCQ quiz
                    </button>
                    <button type="button" className={kind === "paper" ? "active" : ""} onClick={() => setKind("paper")}>
                        Question paper
                    </button>
                    <button type="button" className={kind === "flashcards" ? "active" : ""} onClick={() => setKind("flashcards")}>
                        Flashcards
                    </button>
                    <button type="button" className={kind === "revision" ? "active" : ""} onClick={() => setKind("revision")}>
                        Revision sheet
                    </button>
                    <button type="button" className={kind === "map" ? "active" : ""} onClick={() => setKind("map")}>
                        Concept map
                    </button>
                </div>

                <label className="field">
                    <span>Study context</span>
                    <select value={subjectId} onChange={(e) => chooseSubject(e.target.value)}>
                        <option value="">Standalone (choose documents)</option>
                        {subjects.map((s) => (
                            <option key={s.subject_id} value={s.subject_id}>{s.name}</option>
                        ))}
                    </select>
                </label>

                {subjectId ? (
                    <p className="muted small">
                        Using all {materials.length} study documents in {subject?.name}.
                    </p>
                ) : (
                    <div className="field">
                        <span>Documents</span>
                        <DocPicker
                            docs={materials}
                            selectedIds={activeIds}
                            onToggle={(id) => toggle(activeIds, setSelectedIds, id)}
                            empty="Upload documents in the Library first."
                        />
                    </div>
                )}

                <div className="field-row">
                    <label className="field">
                        <span>Topic (optional)</span>
                        <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Leave empty to cover everything" />
                    </label>
                    {kind !== "revision" && kind !== "map" && (
                        <label className="field">
                            <span>Difficulty</span>
                            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                                <option value="easy">Easy</option>
                                <option value="medium">Medium</option>
                                <option value="hard">Hard</option>
                            </select>
                        </label>
                    )}
                </div>

                {kind === "mcq" || kind === "flashcards" ? (
                    <label className="field">
                        <span>{kind === "mcq" ? "Number of questions (1-30)" : "Number of cards (5-40)"}</span>
                        <input
                            type="number"
                            min={kind === "mcq" ? 1 : 5}
                            max={kind === "mcq" ? 30 : 40}
                            value={kind === "mcq" ? count : cardCount}
                            onChange={(e) => (kind === "mcq" ? setCount : setCardCount)(e.target.value)}
                        />
                    </label>
                ) : kind === "map" ? (
                    <label className="field">
                        <span>Number of concepts (6-25)</span>
                        <input type="number" min={6} max={25} value={mapSize} onChange={(e) => setMapSize(e.target.value)} />
                    </label>
                ) : kind === "paper" ? (
                    <>
                        <div className="field">
                            <span>Past papers (optional)</span>
                            <DocPicker
                                docs={pyqs}
                                selectedIds={pyqIds}
                                onToggle={(id) => toggle(pyqIds, setPyqIds, id)}
                                empty="No past papers yet. Upload one in the Library and tick “past exam paper”."
                            />
                            {pyqs.length > 0 && (
                                <div className="toolbar">
                                    <button
                                        type="button"
                                        className="btn"
                                        disabled={pyqIds.length === 0 || reading}
                                        onClick={handleBlueprint}
                                    >
                                        {reading ? "Reading..." : "Read structure from past papers"}
                                    </button>
                                    <span className="muted small">
                                        Questions follow their style. The structure fills in below so you can edit it.
                                    </span>
                                </div>
                            )}
                            {styleNote && <p className="muted small">Style noticed: {styleNote}</p>}
                        </div>

                        <div className="field-row">
                            <label className="field">
                                <span>Exam type</span>
                                <select value={examType} onChange={(e) => setExamType(e.target.value)}>
                                    <option value="mid_semester">Mid-semester</option>
                                    <option value="end_semester">End-semester</option>
                                    <option value="custom">Custom test</option>
                                </select>
                            </label>
                            <label className="field">
                                <span>Total marks (20-200)</span>
                                <input
                                    type="number"
                                    min={20}
                                    max={200}
                                    value={custom ? customTotal : totalMarks}
                                    disabled={custom}
                                    onChange={(e) => setTotalMarks(e.target.value)}
                                />
                            </label>
                            <label className="field">
                                <span>Duration (minutes)</span>
                                <input type="number" min={10} max={300} value={duration} onChange={(e) => setDuration(e.target.value)} />
                            </label>
                        </div>

                        <label className="check">
                            <input type="checkbox" checked={custom} onChange={(e) => setCustom(e.target.checked)} />
                            Customise sections
                        </label>

                        {custom && (
                            <div className="field">
                                <div className="section-row head">
                                    <span>Title</span><span>Type</span><span>Count</span><span>Marks each</span><span />
                                </div>
                                {sections.map((section, index) => (
                                    <div className="section-row" key={index}>
                                        <input value={section.title} onChange={(e) => updateSection(index, "title", e.target.value)} />
                                        <select value={section.question_type} onChange={(e) => updateSection(index, "question_type", e.target.value)}>
                                            <option value="short_answer">Short answer</option>
                                            <option value="long_answer">Long answer</option>
                                            <option value="numerical">Numerical</option>
                                        </select>
                                        <input type="number" min={1} max={20} value={section.count} onChange={(e) => updateSection(index, "count", e.target.value)} />
                                        <input type="number" min={1} max={20} value={section.marks_each} onChange={(e) => updateSection(index, "marks_each", e.target.value)} />
                                        <button
                                            type="button"
                                            className="btn btn-ghost"
                                            disabled={sections.length === 1}
                                            onClick={() => setSections(sections.filter((_, i) => i !== index))}
                                        >
                                            ×
                                        </button>
                                    </div>
                                ))}
                                <div className="toolbar">
                                    <button
                                        type="button"
                                        className="btn btn-ghost"
                                        disabled={sections.length >= 6}
                                        onClick={() =>
                                            setSections([...sections, { title: `Section ${String.fromCharCode(65 + sections.length)}`, question_type: "short_answer", count: 3, marks_each: 2 }])
                                        }
                                    >
                                        + Add section
                                    </button>
                                    <span className="muted small">Total: {customTotal} marks</span>
                                </div>
                            </div>
                        )}
                    </>
                ) : null}

                {error && <p className="field-error">{error}</p>}
                <UsageNote />

                <button className="btn btn-primary" type="submit" disabled={generating || usage?.remaining === 0}>
                    {generating
                        ? "Generating... this can take a minute"
                        : {
                              mcq: "Generate quiz",
                              paper: "Generate paper",
                              flashcards: "Generate flashcards",
                              revision: "Generate revision sheet",
                              map: "Generate concept map",
                          }[kind]}
                </button>
            </form>

            <section className="stack">
                <h2 className="section-title">Previous practice</h2>
                {history.length === 0 ? (
                    <p className="muted">Nothing generated yet.</p>
                ) : (
                    <div className="list" style={{ alignSelf: "stretch" }}>
                        {history.map((item) => (
                            <Link key={item.assessment_id} to={`/practice/${item.assessment_id}`} className="list-item">
                                <span>
                                    <span className="tag">{(KIND_TAGS[item.kind] ?? "Set").toUpperCase()}</span>{" "}
                                    <strong>{item.title}</strong>
                                </span>
                                <span className="muted small">
                                    {item.best_percent !== null && `best ${item.best_percent}% · `}
                                    {subjects.find((s) => s.subject_id === item.subject_id)?.name ?? "Standalone"} · {formatDate(item.created_at)}
                                </span>
                            </Link>
                        ))}
                    </div>
                )}
            </section>
        </div>
    );
}

export default Practice;