import { useRef, useState } from "react";

import { errorMessage, uploadDocument } from "../api";
import { useApp } from "../AppContext";

function UploadBox({ compact = false, allowPyq = false, onUploaded }) {
    const { refreshDocuments } = useApp();
    const inputRef = useRef(null);
    const [uploading, setUploading] = useState(false);
    const [stage, setStage] = useState("");
    const [dragging, setDragging] = useState(false);
    const [isPyq, setIsPyq] = useState(false);
    const [error, setError] = useState("");

    async function upload(file) {
        if (!file || uploading) return;

        setUploading(true);
        setError("");

        try {
            const result = await uploadDocument(file, isPyq ? "pyq" : "material", setStage);
            await refreshDocuments();
            onUploaded?.(result);
        } catch (err) {
            setError(errorMessage(err, "Upload failed."));
        } finally {
            setUploading(false);
            setStage("");
            if (inputRef.current) inputRef.current.value = "";
        }
    }

    return (
        <div className="stack">
            {allowPyq && (
                <label className="check">
                    <input type="checkbox" checked={isPyq} onChange={(event) => setIsPyq(event.target.checked)} />
                    This is a past exam paper (used to shape practice papers)
                </label>
            )}
            <label
                className={`dropzone ${compact ? "compact" : ""} ${dragging ? "dragging" : ""}`}
                style={{ alignSelf: "stretch" }}
                onDragOver={(event) => {
                    event.preventDefault();
                    setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(event) => {
                    event.preventDefault();
                    setDragging(false);
                    upload(event.dataTransfer.files[0]);
                }}
            >
                <input
                    ref={inputRef}
                    type="file"
                    accept=".pdf,application/pdf"
                    onChange={(event) => upload(event.target.files[0])}
                    hidden
                />
                <strong>
                    {uploading
                        ? stage || "Processing PDF..."
                        : compact
                          ? "+ Add PDF"
                          : "Drop a PDF here or click to browse"}
                </strong>
                {!compact && <span className="muted">PDF only · up to 20 MB</span>}
            </label>
            {error && <p className="field-error">{error}</p>}
        </div>
    );
}

export default UploadBox;