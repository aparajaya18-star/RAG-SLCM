import { useCallback, useEffect, useState } from "react";

import { getDocuments, getMe, getSessions, getSubjects } from "./api";
import { AppContext } from "./AppContext";

function AppProvider({ children }) {
    const [documents, setDocuments] = useState([]);
    const [sessions, setSessions] = useState([]);
    const [subjects, setSubjects] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [locked, setLocked] = useState(false);
    const [user, setUser] = useState("");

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

        const load = useCallback(async () => {
        try {
            await Promise.all([
                refreshDocuments(),
                refreshSessions(),
                refreshSubjects(),
                getMe().then((me) => setUser(me.user)),
            ]);
            setLocked(false);
            setError("");
            return true;
        } catch (err) {
            if (err.response?.status === 401) setLocked(true);
            else setError("Could not reach the server. Is the backend running?");
            return false;
        } finally {
            setLoading(false);
        }
    }, [refreshDocuments, refreshSessions, refreshSubjects]);

    useEffect(() => {
        load();
    }, [load]);

    return (
        <AppContext.Provider
            value={{
                documents,
                sessions,
                subjects,
                loading,
                error,
                setError,
                locked,
                user,
                reload: load,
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