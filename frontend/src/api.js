
import axios from "axios";

const api = axios.create({
    baseURL: "http://localhost:8000",
});

export async function uploadDocument(file) {
    const formData = new FormData();
    formData.append("file", file);

    const response = await api.post(
        "/documents/upload",
        formData
    );

    return response.data;
}

export async function getDocuments() {
    const response = await api.get("/documents");
    return response.data.documents;
}

export async function getDocument(documentId) {
    const response = await api.get(
        `/documents/${documentId}`
    );

    return response.data;
}

export async function deleteDocument(documentId) {
    const response = await api.delete(
        `/documents/${documentId}`
    );

    return response.data;
}

export async function askQuestion(question, documentIds = null) {
    const response = await api.post("/chat/ask", {
        question,
        document_ids: documentIds,
    });

    return response.data;
}