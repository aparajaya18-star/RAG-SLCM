import Icon from "./Icon";
import {useEffect, useState} from "react";
import {distinctTitle} from "./chatTitle";
import App from "./App";
import {api} from "./api";
import {SavedContext, flushSaves} from "./useSaved";
import "./Auth.css";

export default function Auth() {
    const [theme, setTheme] = useState(() => localStorage.getItem("appearance") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
    useEffect(() => {
        document.documentElement.dataset.theme = theme;
        localStorage.setItem("appearance", theme);
    }, [theme]);
    const themeLabel = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    const themeSwitch = <button type="button" className="theme-switch" aria-label={themeLabel} title={themeLabel} onClick={() => setTheme(theme === "dark" ? "light" : "dark")}><Icon name={theme === "dark" ? "sun" : "moon"}/></button>;
    const [account, setAccount] = useState(null);
    const [loading, setLoading] = useState(true);
    const [register, setRegister] = useState(false);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    async function load() {
        const {data: user} = await api.get("/auth/me");
        api.defaults.headers.common["X-User-ID"] = user.user_id;
        const {data: saved} = await api.get("/workspace");
        // Earlier versions left the default subject implicit, even for populated accounts.
        if (!saved.subjects && (saved.sessions?.length || Object.keys(saved.planFiles || {}).length ||
            Object.keys(saved.plans || {}).length || saved.reviews?.length || (await api.get("/documents")).data.documents.length)) {
            saved.subjects = ["General"];
        }
        if (saved.sessions?.some(chat => !chat.title)) {
            const used = new Set(saved.sessions.filter(chat => chat.title).map(chat => chat.title.toLowerCase()));
            for (const chat of [...saved.sessions].reverse()) {
                if (chat.title) continue;
                chat.title = distinctTitle(chat, used);
                used.add(chat.title.toLowerCase());
            }
        }
        setAccount({...user, saved});
    }
    useEffect(() => {
        // Loading the account synchronizes with the server, not derived render state.
        // oxlint-disable-next-line react/set-state-in-effect
        load().catch(err => {
            if(err.response?.status !== 401) setError("Could not reach the server. Please try logging in again.");
        }).finally(() => setLoading(false));
        const expired = () => {setAccount(null); setError("Your session ended or the account changed. Please log in again.");};
        window.addEventListener("session-ended", expired);
        // Recheck on tab focus so a logout in another tab clears private content.
        const focus = () => api.get("/auth/me").catch(() => {});
        window.addEventListener("focus", focus);
        return () => {window.removeEventListener("session-ended", expired); window.removeEventListener("focus", focus);};
    }, []);
    async function submit(event) {
        event.preventDefault(); setBusy(true); setError("");
        const form = new FormData(event.currentTarget);
        try {
            if (register && form.get("password") !== form.get("confirm_password")) {
                setError("Passwords do not match.");
                return;
            }
            delete api.defaults.headers.common["X-User-ID"];
            await api.post(register ? "/auth/register" : "/auth/login", Object.fromEntries(form));
            await load();
            setRegister(false);
        } catch(err) {
            const detail = err.response?.data?.detail;
            setError(typeof detail === "string" ? detail : "Unable to sign in. Check your details and try again.");
        } finally {setBusy(false);}
    }
    async function logout() {
        setBusy(true);
        try {await flushSaves(); await api.post("/auth/logout"); setAccount(null); setRegister(false); setError(""); delete api.defaults.headers.common["X-User-ID"];}
        catch {setError("Logout failed. Please try again.");}
        finally {setBusy(false);}
    }
    if(loading) return <main className="auth-screen">Loading your account…</main>;
    const nameField = <label>Your name<input name="name" autoComplete="name" required maxLength={80} aria-describedby="name-help"/><small id="name-help">This name will appear on your workspace page.</small></label>;
    if(account && !account.name) return <main className="auth-screen"><form className="auth-card" onSubmit={async event => {
        event.preventDefault();
        const name = new FormData(event.currentTarget).get("name");
        setBusy(true);
        try {
            const {data} = await api.put("/auth/profile", {name});
            setAccount(previous => ({...previous, name:data.name}));
            setError("");
        } catch {setError("Could not save your name. Please try again.");}
        finally {setBusy(false);}
    }}><h1>What’s your name?</h1>{nameField}{error && <p role="alert">{error}</p>}<button disabled={busy}>Continue</button><button type="button" onClick={logout}>Log out</button></form></main>;
    if(account) return <SavedContext.Provider key={account.user_id} value={account.saved}>
        <App accountControls={<div className="account-bar">{themeSwitch}<span title={account.name}>{account.name}</span>{error && <span role="alert">{error}</span>}<button className="icon-action" aria-label="Log out" title="Log out" disabled={busy} onClick={logout}><Icon name="logout"/></button></div>} />
    </SavedContext.Provider>;
    return <main className="auth-screen"><form className="auth-card" onSubmit={submit}>
        <div className="auth-heading"><span>RAG-SLCM</span>{themeSwitch}</div><h1>{register ? "Create your account" : "Welcome back"}</h1>
        <p>Log in to access your private PDFs and study chats.</p>
        {register && nameField}
        <label>Registration number<input name="user_id" autoComplete="username" required minLength={3} maxLength={64} pattern="[A-Za-z0-9_.\-]+" /></label>
        <label>Password<input name="password" type="password" autoComplete={register ? "new-password" : "current-password"} required minLength={10} maxLength={128}/></label>
        {register && <label>Confirm password<input name="confirm_password" type="password" autoComplete="new-password" required minLength={10} maxLength={128}/></label>}
        {register && <small>Use at least 10 characters for your password.</small>}
        {error && <p role="alert">{error}</p>}
        <button disabled={busy}>{busy ? "Please wait…" : register ? "Create account" : "Log in"}</button>
        <button type="button" disabled={busy} onClick={() => {setRegister(!register); setError("");}}>{register ? "Already have an account? Log in" : "New here? Create an account"}</button>
    </form></main>;
}
