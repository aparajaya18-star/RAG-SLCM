import { useCallback, useEffect, useState } from "react";

import { getDocuments, getMe, getSessions, getSubjects, getUsage, onCharged } from "./api";
import { AppContext } from "./AppContext";

function AppProvider({ children }) {
    const [documents, setDocuments] = useState([]);
    const [sessions, setSessions] = useState([]);
    const [subjects, setSubjects] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [locked, setLocked] = useState(false);
    const [user, setUser] = useState("");
    const [guest, setGuest] = useState(false);
    const [usage, setUsage] = useState(null);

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

    const refreshUsage = useCallback(async () => {
        try {
            setUsage(await getUsage());
        } catch {
            return;
        }
    }, []);

    const load = useCallback(async () => {
        try {
            await Promise.all([
                refreshDocuments(),
                refreshSessions(),
                refreshSubjects(),
                getMe().then((me) => {
                    setUser(me.user);
                    setGuest(me.guest);
                }),
                refreshUsage(),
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
    }, [refreshDocuments, refreshSessions, refreshSubjects, refreshUsage]);

    useEffect(() => {
        load();
    }, [load]);

    useEffect(() => onCharged(refreshUsage), [refreshUsage]);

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
                guest,
                usage,
                refreshUsage,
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