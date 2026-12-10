import { Navigate, Route, Routes } from "react-router-dom";

import { useApp } from "./AppContext";
import Landing from "./components/Landing";
import Sidebar from "./components/Sidebar";
import Home from "./pages/Home";
import Chat from "./pages/Chat";
import Library from "./pages/Library";
import Reader from "./pages/Reader";
import Subjects from "./pages/Subjects";
import SubjectDetail from "./pages/SubjectDetail";
import Practice from "./pages/Practice";
import Assessment from "./pages/Assessment";

import "./App.css";

function App() {
    const { error, setError, locked, loading } = useApp();

    if (loading) return <div className="splash">Loading</div>;
    if (locked) return <Landing />;

    return (
        <div className="app">
            <Sidebar />
            <main className="main">
                {error && (
                    <div className="banner">
                        <span>{error}</span>
                        <button onClick={() => setError("")}>Dismiss</button>
                    </div>
                )}
                <Routes>
                    <Route path="/" element={<Home />} />
                    <Route path="/ask" element={<Chat />} />
                    <Route path="/ask/:sessionId" element={<Chat />} />
                    <Route path="/library" element={<Library />} />
                    <Route path="/read/:documentId" element={<Reader />} />
                    <Route path="/subjects" element={<Subjects />} />
                    <Route path="/subjects/:subjectId" element={<SubjectDetail />} />
                    <Route path="/practice" element={<Practice />} />
                    <Route path="/practice/:assessmentId" element={<Assessment />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </main>
        </div>
    );
}

export default App;