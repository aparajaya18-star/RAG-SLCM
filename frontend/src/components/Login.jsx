import { useState } from "react";

import { setAccessKey } from "../api";
import { APP_NAME } from "../brand";

function Login({ onSubmit }) {
    const [key, setKey] = useState("");
    const [failed, setFailed] = useState(false);

    async function submit(event) {
        event.preventDefault();
        setAccessKey(key.trim());
        setFailed(!(await onSubmit()));
    }

    return (
        <div className="login">
            <form className="card stack" onSubmit={submit}>
                <h1>{APP_NAME}</h1>
                <label className="field">
                    Access key
                    <input
                        type="password"
                        value={key}
                        onChange={(event) => setKey(event.target.value)}
                        autoFocus
                    />
                </label>
                {failed && <p className="field-error">That key didn't work.</p>}
                <button className="btn btn-primary" type="submit" disabled={!key.trim()}>
                    Enter
                </button>
            </form>
        </div>
    );
}

export default Login;