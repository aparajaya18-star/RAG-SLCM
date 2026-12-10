import { useEffect, useState } from "react";

import { errorMessage, getAuthConfig, signIn, startGuest } from "../api";
import { useApp } from "../AppContext";
import { APP_NAME } from "../brand";
import Logo from "./Logo";
import Plate from "./Plate";

const FALLBACK = { limit: 50, guest_limit: 10, guest_hours: 12, max_docs: 30, guest_docs: 3 };

function firstView() {
    try {
        const next = sessionStorage.getItem("landing_view");
        sessionStorage.removeItem("landing_view");
        return next === "register" || next === "login" ? next : "home";
    } catch {
        return "home";
    }
}

function Landing() {
    const { reload } = useApp();
    const [view, setView] = useState(firstView);
    const [info, setInfo] = useState(FALLBACK);
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        getAuthConfig().then(setInfo).catch(() => {});
    }, []);

    function show(next) {
        setView(next);
        setError("");
    }

    async function run(action, fallback) {
        setBusy(true);
        setError("");
        try {
            await action();
            await reload();
        } catch (err) {
            setError(errorMessage(err, fallback));
            setBusy(false);
        }
    }

    function submit(event) {
        event.preventDefault();
        run(
            () => signIn(view, username.trim(), password),
            view === "register" ? "Could not create the account." : "Could not sign in."
        );
    }

    const guest = () => run(startGuest, "Could not start a guest session.");
    const registering = view === "register";

    return (
        <div className="landing">
            <header className="land-bar">
                <button className="land-brand" onClick={() => show("home")}>
                    <Logo size={30} />
                    <span className="brand-name">{APP_NAME}</span>
                </button>
                <nav className="land-actions">
                    <button className="link-btn" onClick={() => show("login")}>Sign in</button>
                    <button className="btn btn-primary" onClick={() => show("register")}>Create account</button>
                </nav>
            </header>

            {view === "home" ? (
                <>
                    <section className="land-hero">
                        <div className="land-copy">
                            <span className="tag tag-dark stamp">Study assistant</span>
                            <h1>Ask your own notes.</h1>
                            <p className="lede">
                                Upload your PDFs and get answers that quote the exact page. Turn the same material
                                into quizzes and full practice papers.
                            </p>
                            <div className="toolbar">
                                <button className="btn btn-primary" onClick={() => show("register")}>Create account</button>
                                <button className="btn" onClick={guest} disabled={busy}>Try as guest</button>
                            </div>
                            {error && <p className="field-error">{error}</p>}
                            <p className="fineprint">
                                Guest chats are deleted after {info.guest_hours} hours. Accounts get {info.limit} AI
                                messages a day.
                            </p>
                        </div>
                        <Plate />
                    </section>

                    <section className="steps">
                        <article>
                            <span className="step-no">01</span>
                            <h3>Upload</h3>
                            <p>Add lecture notes, slides or textbook chapters as PDFs. Group them by subject.</p>
                        </article>
                        <article>
                            <span className="step-no">02</span>
                            <h3>Ask</h3>
                            <p>Every answer comes with the passages it used, and links back to the page.</p>
                        </article>
                        <article>
                            <span className="step-no">03</span>
                            <h3>Practise</h3>
                            <p>Generate quizzes and papers from your material, then get written answers marked.</p>
                        </article>
                    </section>

                    <section className="compare">
                        <div className="card">
                            <h3>Guest</h3>
                            <ul>
                                <li>No sign-up</li>
                                <li>Chats deleted after {info.guest_hours} hours</li>
                                <li>Up to {info.guest_docs} documents</li>
                                <li>{info.guest_limit} AI messages a day</li>
                            </ul>
                            <button className="btn" onClick={guest} disabled={busy}>Try as guest</button>
                        </div>
                        <div className="card featured">
                            <h3>Account</h3>
                            <ul>
                                <li>Chats, subjects and practice saved</li>
                                <li>Private to you</li>
                                <li>Up to {info.max_docs} documents</li>
                                <li>{info.limit} AI messages a day</li>
                            </ul>
                            <button className="btn btn-primary" onClick={() => show("register")}>Create account</button>
                        </div>
                    </section>
                </>
            ) : (
                <main className="auth">
                    <form className="card auth-card" onSubmit={submit}>
                        <h1>{registering ? "Create an account" : "Sign in"}</h1>
                        <label className="field">
                            Username
                            <input
                                value={username}
                                onChange={(event) => setUsername(event.target.value)}
                                autoComplete="username"
                                autoCapitalize="none"
                                spellCheck={false}
                                autoFocus
                            />
                        </label>
                        <label className="field">
                            Password
                            <input
                                type="password"
                                value={password}
                                onChange={(event) => setPassword(event.target.value)}
                                autoComplete={registering ? "new-password" : "current-password"}
                            />
                        </label>
                        {registering && (
                            <p className="fineprint">
                                Usernames use 3 to 32 letters, numbers, hyphens or underscores. Passwords need at
                                least 8 characters.
                            </p>
                        )}
                        {error && <p className="field-error" role="alert">{error}</p>}
                        <button className="btn btn-primary" type="submit" disabled={busy || !username.trim() || !password}>
                            {registering ? "Create account" : "Sign in"}
                        </button>
                        <p className="auth-switch">
                            {registering ? "Already have an account?" : "New here?"}{" "}
                            <button type="button" className="link-btn" onClick={() => show(registering ? "login" : "register")}>
                                {registering ? "Sign in" : "Create an account"}
                            </button>
                        </p>
                        <div className="auth-guest">
                            <span className="fineprint">Just looking around?</span>
                            <button type="button" className="btn" onClick={guest} disabled={busy}>Continue as guest</button>
                        </div>
                    </form>
                </main>
            )}

            <footer className="land-foot">
                <span>{APP_NAME}</span>
                <span>Answers come from your own PDFs. Check anything important against the source.</span>
            </footer>
        </div>
    );
}

export default Landing;
