
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import {
    uploadDocument,
    getDocuments,
    deleteDocument,
    askQuestion,
} from "./api";

import "./App.css";

function App() {
    const [documents, setDocuments] = useState([]);
    const [selectedDocumentIds, setSelectedDocumentIds] = useState([]);

    const [file, setFile] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [loadingDocuments, setLoadingDocuments] = useState(true);
    const [deletingId, setDeletingId] = useState(null);

    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);
    const [asking, setAsking] = useState(false);

    const [error, setError] = useState("");

    // Load the document library when the application starts.
    useEffect(() => {
        async function loadDocuments() {
            try {
                const result = await getDocuments();

                setDocuments(result);

                // Select all existing documents by default.
                setSelectedDocumentIds(
                    result.map((document) => document.document_id)
                );
            } catch (err) {
                setError("Could not load your document library.");
            } finally {
                setLoadingDocuments(false);
            }
        }

        loadDocuments();
    }, []);

    // Upload a new PDF.
    async function handleUpload() {
        if (!file || uploading) return;

        setUploading(true);
        setError("");

        try {
            const result = await uploadDocument(file);

            setDocuments((previous) => [
                ...previous,
                {
                    document_id: result.document_id,
                    filename: result.filename,
                    pages: result.pages,
                    chunks: result.chunks,
                },
            ]);

            // Automatically include the newly uploaded document.
            setSelectedDocumentIds((previous) => [
                ...previous,
                result.document_id,
            ]);

            setFile(null);

            // Reset the native file input.
            const input = document.getElementById("document-upload");
            if (input) input.value = "";

        } catch (err) {
            setError(
                err.response?.data?.detail || "Document upload failed."
            );
        } finally {
            setUploading(false);
        }
    }

    // Toggle a document's inclusion in retrieval.
    function toggleDocument(documentId) {
        setSelectedDocumentIds((previous) => {
            if (previous.includes(documentId)) {
                return previous.filter((id) => id !== documentId);
            }

            return [...previous, documentId];
        });
    }

    // Delete a document and its stored chunks.
    async function handleDelete(documentId) {
        if (deletingId) return;

        const confirmed = window.confirm(
            "Delete this document? Its stored chunks will also be removed."
        );

        if (!confirmed) return;

        setDeletingId(documentId);
        setError("");

        try {
            await deleteDocument(documentId);

            setDocuments((previous) =>
                previous.filter(
                    (document) => document.document_id !== documentId
                )
            );

            setSelectedDocumentIds((previous) =>
                previous.filter((id) => id !== documentId)
            );

        } catch (err) {
            setError(
                err.response?.data?.detail || "Could not delete document."
            );
        } finally {
            setDeletingId(null);
        }
    }

    // Ask a question using the selected documents.
    async function handleAsk(event) {
        event.preventDefault();

        const currentQuestion = question.trim();

        if (!currentQuestion || asking) return;

        if (selectedDocumentIds.length === 0) {
            setError("Select at least one document before asking a question.");
            return;
        }

        setError("");

        setMessages((previous) => [
            ...previous,
            { role: "user", content: currentQuestion },
        ]);

        setQuestion("");
        setAsking(true);

        try {
            const result = await askQuestion(
                currentQuestion,
                selectedDocumentIds
            );

            setMessages((previous) => [
                ...previous,
                {
                    role: "assistant",
                    content: result.answer,
                    sources: result.sources,
                },
            ]);

        } catch (err) {
            setError(
                err.response?.data?.detail || "Could not generate an answer."
            );
        } finally {
            setAsking(false);
        }
    }

    function startNewChat() {
        if (asking) return;

        setMessages([]);
        setQuestion("");
        setError("");
    }

    return (
        <div className="app-layout">

            {/* Sidebar */}
            <aside className="sidebar">

                <div className="brand">
                    <div className="brand-icon">R</div>
                    <div>
                        <h1>RAG-SLCM</h1>
                        <span>STUDY WORKSPACE</span>
                    </div>
                </div>

                <button
                    className="new-chat-button"
                    onClick={startNewChat}
                    disabled={asking}
                >
                    <span>＋</span> New chat
                </button>

                <div className="sidebar-section">
                    <div className="section-heading">
                        <span>MY MATERIALS</span>
                        <span className="count-badge">
                            {documents.length}
                        </span>
                    </div>

                    {loadingDocuments ? (
                        <p className="sidebar-muted">Loading materials...</p>
                    ) : documents.length === 0 ? (
                        <p className="sidebar-muted">
                            Your library is empty. Upload a PDF to get started.
                        </p>
                    ) : (
                        <div className="document-list">
                            {documents.map((document) => {
                                const selected = selectedDocumentIds.includes(
                                    document.document_id
                                );

                                return (
                                    <div
                                        className={`document-item ${
                                            selected ? "selected" : ""
                                        }`}
                                        key={document.document_id}
                                    >
                                        <label className="document-label">
                                            <input
                                                type="checkbox"
                                                checked={selected}
                                                onChange={() =>
                                                    toggleDocument(
                                                        document.document_id
                                                    )
                                                }
                                            />

                                            <span className="pdf-icon">
                                                PDF
                                            </span>

                                            <span className="document-name">
                                                {document.filename}
                                            </span>
                                        </label>

                                        <button
                                            className="delete-document"
                                            onClick={() =>
                                                handleDelete(
                                                    document.document_id
                                                )
                                            }
                                            disabled={deletingId !== null}
                                            title="Delete document"
                                        >
                                            ×
                                        </button>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>

                <div className="sidebar-footer">
                    <div className="status-dot" />
                    <span>Study assistant ready</span>
                </div>

            </aside>

            {/* Main workspace */}
            <main className="main-workspace">

                <header className="topbar">
                    <div>
                        <span className="breadcrumb">Workspace</span>
                        <span className="breadcrumb-divider">/</span>
                        <span className="breadcrumb-current">Study assistant</span>
                    </div>

                    <div className="selection-status">
                        {selectedDocumentIds.length} of {documents.length} selected
                    </div>
                </header>

                <section className="chat-container">

                    <div className="chat-header">
                        <div>
                            <h2>Study assistant</h2>
                            <p>
                                Ask questions and learn from your uploaded materials.
                            </p>
                        </div>
                    </div>

                    {/* Messages */}
                    <div className="messages">

                        {messages.length === 0 && (
                            <div className="welcome-screen">
                                <div className="welcome-icon">✦</div>

                                <h2>What are we studying today?</h2>

                                <p>
                                    Ask a question about your course materials.
                                    I'll retrieve relevant passages and explain them.
                                </p>

                                {documents.length === 0 ? (
                                    <div className="empty-library-notice">
                                        <strong>No materials uploaded yet</strong>
                                        <span>
                                            Upload a PDF using the sidebar to begin.
                                        </span>
                                    </div>
                                ) : selectedDocumentIds.length === 0 ? (
                                    <div className="empty-library-notice">
                                        <strong>No documents selected</strong>
                                        <span>
                                            Select one or more PDFs from your library.
                                        </span>
                                    </div>
                                ) : (
                                    <div className="selected-materials">
                                        Using {selectedDocumentIds.length} selected
                                        {selectedDocumentIds.length === 1
                                            ? " document"
                                            : " documents"}
                                    </div>
                                )}
                            </div>
                        )}

                        {messages.map((message, index) => (
                            <div
                                key={index}
                                className={`message-row ${message.role}`}
                            >
                                <div className="message-avatar">
                                    {message.role === "user" ? "Y" : "✦"}
                                </div>

                                <div className="message-body">
                                    <div className="message-author">
                                        {message.role === "user"
                                            ? "You"
                                            : "RAG-SLCM"}
                                    </div>

                                    <div className="markdown-content">
                                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                            {message.content}
                                        </ReactMarkdown>
                                    </div>

                                    {message.sources?.length > 0 && (
                                        <details className="sources-panel">
                                            <summary>
                                                Sources · {message.sources.length} passages
                                            </summary>

                                            <div className="sources-list">
                                                {message.sources.map((source) => (
                                                    <div
                                                        className="source-item"
                                                        key={source.id}
                                                    >
                                                        <div className="source-heading">
                                                            <span className="source-id">
                                                                {source.id}
                                                            </span>

                                                            <strong>
                                                                {source.filename}
                                                            </strong>

                                                            <span>
                                                                Page {source.page}
                                                            </span>
                                                        </div>

                                                        {source.excerpt && (
                                                            <p>{source.excerpt}</p>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        </details>
                                    )}
                                </div>
                            </div>
                        ))}

                        {asking && (
                            <div className="message-row assistant">
                                <div className="message-avatar">✦</div>
                                <div className="message-body">
                                    <div className="message-author">RAG-SLCM</div>
                                    <p className="thinking-indicator">
                                        Finding relevant passages and generating an answer...
                                    </p>
                                </div>
                            </div>
                        )}

                    </div>

                    {/* Error display */}
                    {error && (
                        <div className="error-message">
                            {error}
                            <button onClick={() => setError("")}>×</button>
                        </div>
                    )}

                    {/* Question input */}
                    <form className="chat-input-area" onSubmit={handleAsk}>
                        <textarea
                            value={question}
                            onChange={(event) => setQuestion(event.target.value)}
                            onKeyDown={(event) => {
                                if (
                                    event.key === "Enter" &&
                                    !event.shiftKey
                                ) {
                                    event.preventDefault();
                                    handleAsk(event);
                                }
                            }}
                            placeholder="Ask anything about your course materials..."
                            rows={2}
                            disabled={asking}
                        />

                        <div className="input-bottom">
                            <span>
                                {selectedDocumentIds.length} documents selected
                                · Enter to send
                            </span>

                            <button
                                type="submit"
                                disabled={
                                    asking ||
                                    !question.trim() ||
                                    selectedDocumentIds.length === 0
                                }
                            >
                                {asking ? "Thinking..." : "Send ↗"}
                            </button>
                        </div>
                    </form>

                </section>

            </main>

            {/* Upload panel */}
            <aside className="upload-panel">
                <div className="upload-panel-header">
                    <h3>Upload materials</h3>
                    <p>Add PDFs to your study library.</p>
                </div>

                <label className="upload-dropzone" htmlFor="document-upload">
                    <div className="upload-icon">↑</div>
                    <strong>
                        {file ? file.name : "Choose a PDF"}
                    </strong>
                    <span>
                        {file
                            ? "Ready to upload"
                            : "Click to browse your files"}
                    </span>

                    <input
                        id="document-upload"
                        type="file"
                        accept=".pdf,application/pdf"
                        onChange={(event) =>
                            setFile(event.target.files[0] || null)
                        }
                    />
                </label>

                <button
                    className="upload-button"
                    onClick={handleUpload}
                    disabled={!file || uploading}
                >
                    {uploading ? "Processing PDF..." : "Upload document"}
                </button>

                <div className="upload-info">
                    <strong>Supported format</strong>
                    <span>PDF · Maximum 20 MB</span>
                </div>

                <div className="upload-info">
                    <strong>How it works</strong>
                    <span>
                        Your PDF is processed into searchable passages so you
                        can ask questions about its contents.
                    </span>
                </div>
            </aside>

        </div>
    );
}

export default App;