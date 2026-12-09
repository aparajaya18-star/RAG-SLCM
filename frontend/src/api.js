import axios from "axios";

export const API_URL =
    import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? "http://localhost:8000" : "/api");

export function getAccessKey() {
    try {
        return localStorage.getItem("access_key") ?? "";
    } catch {
        return "";
    }
}

export function setAccessKey(key) {
    try {
        localStorage.setItem("access_key", key);
    } catch {
        return;
    }
}

const keyQuery = () => {
    const key = getAccessKey();
    return key ? `?key=${encodeURIComponent(key)}` : "";
};

const api = axios.create({
    baseURL: API_URL,
});

api.interceptors.request.use((config) => {
    const key = getAccessKey();
    if (key) config.headers["X-Access-Key"] = key;
    return config;
});

const unwrap = (request) => request.then((response) => response.data);

export function errorMessage(error, fallback) {
    const detail = error.response?.data?.detail;
    return typeof detail === "string" ? detail : fallback;
}

export async function uploadDocument(file, documentType = "material", report) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("document_type", documentType);

    const job = crypto.randomUUID();
    let active = true;
    const timer = setInterval(async () => {
        try {
            const { data } = await api.get(`/processing/${job}`);
            if (active && data.stage) report?.(data.stage);
        } catch {
            // Progress is optional while the upload is running.
        }
    }, 350);

    try {
        return await unwrap(api.post("/documents/upload", formData, {
            params: { job },
            onUploadProgress: ({ progress }) => {
                if (active && progress != null) report?.(`Uploading ${Math.round(progress * 100)}%`);
            }
        }));
    } finally {
        active = false;
        clearInterval(timer);
    }
}

export const getMe = () => unwrap(api.get("/me"));

export function signOut() {
    setAccessKey("");
    window.location.reload();
}

export const getDocuments = () =>
    unwrap(api.get("/documents")).then((data) => data.documents);
export const deleteDocument = (id) => unwrap(api.delete(`/documents/${id}`));
export const moveDocument = (id, subjectId) =>
    unwrap(api.patch(`/documents/${id}`, { subject_id: subjectId }));

export const getSubjects = () =>
    unwrap(api.get("/subjects")).then((data) => data.subjects);
export const createSubject = (body) => unwrap(api.post("/subjects", body));
export const getSubject = (id) => unwrap(api.get(`/subjects/${id}`));
export const updateSubject = (id, body) => unwrap(api.patch(`/subjects/${id}`, body));
export const deleteSubject = (id) => unwrap(api.delete(`/subjects/${id}`));

export const getSessions = (subjectId) =>
    unwrap(api.get("/sessions", { params: subjectId ? { subject_id: subjectId } : {} }))
        .then((data) => data.sessions);
export const createSession = (body = {}) => unwrap(api.post("/sessions", body));
export const getSession = (id) => unwrap(api.get(`/sessions/${id}`));
export const updateSession = (id, body) => unwrap(api.patch(`/sessions/${id}`, body));
export const deleteSession = (id) => unwrap(api.delete(`/sessions/${id}`));
export const askInSession = (id, question, documentIds, mode, level) =>
    unwrap(api.post(`/sessions/${id}/ask`, { question, document_ids: documentIds, mode, level }));

export const createMcqs = (body) => unwrap(api.post("/practice/mcq", body));
export const createPaper = (body) => unwrap(api.post("/practice/paper", body));
export const getAssessments = (params = {}) =>
    unwrap(api.get("/practice", { params })).then((data) => data.assessments);
export const getAssessment = (id) => unwrap(api.get(`/practice/${id}`));
export const moveAssessment = (id, subjectId) =>
    unwrap(api.patch(`/practice/${id}`, { subject_id: subjectId }));
export const deleteAssessment = (id) => unwrap(api.delete(`/practice/${id}`));
export const documentFileUrl = (id, page) =>
    `${API_URL}/documents/${id}/file${keyQuery()}${page ? `#page=${page}` : ""}`;
export const setDocumentType = (id, documentType) =>
    unwrap(api.patch(`/documents/${id}`, { document_type: documentType }));
export const readBlueprint = (documentIds) =>
    unwrap(api.post("/practice/blueprint", { document_ids: documentIds }));
export const submitAttempt = (id, body) => unwrap(api.post(`/practice/${id}/attempts`, body));
export const getAttempts = (id) =>
    unwrap(api.get(`/practice/${id}/attempts`)).then((data) => data.attempts);
export const uploadPlan = (id, file) => {
    const form = new FormData();
    form.append("file", file);
    return unwrap(api.put(`/course-plans/${id}`, form)).then((data) => data.lines);
};
export const getPlan = (subjectId) => unwrap(api.get(`/subjects/${subjectId}/plan`));
export const savePlan = (subjectId, lines) => unwrap(api.put(`/subjects/${subjectId}/plan`, { lines }));
export const togglePlanItem = (subjectId, itemId, done) =>
    unwrap(api.patch(`/subjects/${subjectId}/plan/${itemId}`, { done }));
export const deleteSubjectPlan = (subjectId) => unwrap(api.delete(`/subjects/${subjectId}/plan`));
export const planPdfUrl = (subjectId) => `${API_URL}/course-plans/${subjectId}${keyQuery()}`;