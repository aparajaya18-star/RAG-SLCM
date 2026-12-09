
import axios from "axios";

export const api = axios.create({
    baseURL: "/api",
    withCredentials: true,
    headers: {"X-Requested-With": "RAG-SLCM"},
});

api.interceptors.response.use(response => response, error => {
    if(api.defaults.headers.common["X-User-ID"] && error.response?.status === 401 && !["/auth/login", "/auth/register"].includes(error.config?.url)) {
        window.dispatchEvent(new Event("session-ended"));
    }
    return Promise.reject(error);
});

export async function uploadDocument(file, report) {
    const formData = new FormData();
    formData.append("file", file);

    const job = crypto.randomUUID();
    let active = true;
    const timer = setInterval(async () => {
        try {
            const {data} = await api.get("/processing/"+job);
            if (active && data.stage) report(data.stage);
        } catch { /* Progress is optional while the upload is running. */ }
    }, 350);
    try {
        const response = await api.post("/documents/upload", formData, {
            params: {job},
            onUploadProgress: ({progress}) => {
                if (active && progress != null) report("Uploading "+Math.round(progress*100)+"%");
            }
        });
        return response.data;
    } finally {
        active = false;
        clearInterval(timer);
    }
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

export async function askQuestion(question, documentIds, mode, level, history) {
    const response = await api.post("/chat/ask", {
        question, mode, level, history,
        document_ids: documentIds,
    });

    return response.data;
}
export async function uploadPlan(id,file){
    const form=new FormData();
    form.append("file",file);
    return (await api.put("/course-plans/"+id,form)).data.lines;
}

export async function deletePlan(id) {
    await api.delete("/course-plans/"+id);
}
