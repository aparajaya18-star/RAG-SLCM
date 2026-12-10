import { Link, NavLink } from "react-router-dom";
import { APP_NAME, TAGLINE } from "../brand";
import Logo from "./Logo";
import { getAccessKey, signOut } from "../api";
import { useApp } from "../AppContext";
import UsageGauge from "./UsageGauge";

const links = [
    { to: "/", label: "Home", end: true },
    { to: "/ask", label: "Ask AI" },
    { to: "/subjects", label: "Subjects" },
    { to: "/practice", label: "Practice" },
    { to: "/library", label: "Library" },
];

function Sidebar() {
    const { sessions, user, guest, usage } = useApp();

    function leave() {
        if (guest && !window.confirm("Ending the session deletes everything in it. Continue?")) return;
        signOut();
    }

    return (
        <aside className="sidebar">
            <Link to="/" className="brand">
                <Logo />
                <span>
                    <span className="brand-name">{APP_NAME}</span>
                    <span className="brand-tag">{TAGLINE}</span>
                </span>
            </Link>

            <nav className="nav">
                {links.map((link) => (
                    <NavLink
                        key={link.to}
                        to={link.to}
                        end={link.end}
                        className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
                    >
                        {link.label}
                    </NavLink>
                ))}
            </nav>

            <div className="recent">
                <h4>Recent chats</h4>
                {sessions.length === 0 ? (
                    <p className="muted small">No chats yet.</p>
                ) : (
                    sessions.slice(0, 8).map((session) => (
                        <NavLink
                            key={session.session_id}
                            to={`/ask/${session.session_id}`}
                            className={({ isActive }) => (isActive ? "recent-link active" : "recent-link")}
                        >
                            {session.title}
                        </NavLink>
                    ))
                )}
            </div>

            {user && getAccessKey() && (
                <div className="account">
                    <p className="account-name">{guest ? "Guest session" : user}</p>
                    {usage && <UsageGauge usage={usage} />}
                    {guest && (
                        <p className="account-note">
                            Chats here are deleted after {usage?.guest_hours ?? 12} hours.
                        </p>
                    )}
                    <div className="account-actions">
                        {guest && (
                            <button className="btn btn-primary btn-small" onClick={() => signOut("register")}>
                                Create account
                            </button>
                        )}
                        <button className="link-btn" onClick={leave}>
                            {guest ? "End session" : "Sign out"}
                        </button>
                    </div>
                </div>
            )}
        </aside>
    );
}

export default Sidebar;