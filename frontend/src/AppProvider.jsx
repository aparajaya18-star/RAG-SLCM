import { useCallback, useEffect, useState } from "react";

import { getDocuments, getSessions, getSubjects } from "./api";
import { AppContext } from "./AppContext";

function AppProvider({ children }) {
    const [documents, setDocuments] = useState([]);
    const [sessions, setSessions] = useState([]);
    const [subjects, setSubjects] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    const refreshDocuments = useCallback(
        async () => setDocuments(await getDocuments()),
        []
    );

    const refreshSessions = useCallback(
        async () => setSessions(await getSessions()),
        []
    );

    const refreshSubjects = useCallback(
        async () => setSubjects(await getSubjects()),
        []
    );

    useEffect(() => {
        Promise.all([refreshDocuments(), refreshSessions(), refreshSubjects()])
            .catch(() => setError("Could not reach the server. Is the backend running?"))
            .finally(() => setLoading(false));
    }, [refreshDocuments, refreshSessions, refreshSubjects]);

    return (
        <AppContext.Provider
            value={{
                documents,
                sessions,
                subjects,
                loading,
                error,
                setError,
                refreshDocuments,
                refreshSessions,
                refreshSubjects,
            }}
        >
            {children}
        </AppContext.Provider>
    );
}

export default AppProvider;