import {createContext, useContext, useState, useEffect, useRef} from "react";
import {api} from "./api";

const pending = new Set();
export async function flushSaves() {
    await Promise.all([...pending]);
}

export const SavedContext = createContext({});

export function useSaved(key, initial) {
    const saved = useContext(SavedContext);
    const [value, set] = useState(() => saved[key] ?? initial);
    const previous = useRef(value);
    const queue = useRef(Promise.resolve());
    useEffect(() => {
        if(previous.current === value) return;
        previous.current = value;
        // Capture the account when queuing; never save old state into a new account.
        const user = api.defaults.headers.common["X-User-ID"];
        const operation = queue.current.catch(() => {}).then(() => api.put("/workspace/"+key, {value}, {headers:{"X-User-ID":user}}));
        pending.add(operation);
        queue.current = operation;
        operation.catch(err => {
            if(err.response?.status !== 401) window.alert("Your latest changes could not be saved. Please check your connection.");
        }).finally(() => pending.delete(operation));
    }, [key,value]);
    return [value,set];
}
