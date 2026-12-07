import {useState, useEffect} from "react";

export function useSaved(key, initial) {
    const [value, set] = useState(() => JSON.parse(localStorage.getItem(key) ?? "null") ?? initial);
    useEffect(() => {
        try { localStorage.setItem(key, JSON.stringify(value)); }
        catch { window.alert("Browser storage full. Recent changes could not be saved."); }
    }, [key,value]);
    return [value,set];
}
