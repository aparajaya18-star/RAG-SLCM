import { Link } from "react-router-dom";

import { useApp } from "../AppContext";
import { APP_NAME } from "../brand";
import BookStack from "../components/BookStack";

function Home() {
    const { documents, sessions } = useApp();

    return (
        <div className="page">
            <section className="hero">
                <div className="hero-text">
                    <span className="tag tag-dark">{APP_NAME}</span>
                    <h1>What are we studying today?</h1>
                    <p>
                        Upload your notes, ask questions, and practise with quizzes and papers made from your own
                        material.
                    </p>
                    <p className="muted">
                        {documents.length} documents · {sessions.length} chats
                    </p>
                </div>
                <div className="hero-art">
                    <BookStack />
                </div>
            </section>

            <section className="action-grid">
                <Link to="/library" className="action-card gold">
                    <h3>Upload material</h3>
                    <p>Add a PDF and start studying right away.</p>
                    <span className="arrow">→</span>
                </Link>
                <Link to="/ask" className="action-card rose">
                    <h3>Ask AI</h3>
                    <p>Answers from your own material, with page-level sources.</p>
                    <span className="arrow">→</span>
                </Link>
                <Link to="/subjects" className="action-card ink">
                    <h3>My Subjects</h3>
                    <p>Organise courses, materials, chats and practice.</p>
                    <span className="arrow">→</span>
                </Link>
                <Link to="/practice" className="action-card paper">
                    <h3>Practice</h3>
                    <p>Quizzes and full practice papers.</p>
                    <span className="arrow">→</span>
                </Link>
            </section>

            <section>
                <h2 className="section-title">Recent chats</h2>
                {sessions.length === 0 ? (
                    <p className="muted">Nothing yet. Your chats will show up here.</p>
                ) : (
                    <div className="list">
                        {sessions.slice(0, 5).map((session) => (
                            <Link key={session.session_id} to={`/ask/${session.session_id}`} className="list-item">
                                <strong>{session.title}</strong>
                                <span className="muted small">{session.message_count} messages</span>
                            </Link>
                        ))}
                    </div>
                )}
            </section>
        </div>
    );
}

export default Home;