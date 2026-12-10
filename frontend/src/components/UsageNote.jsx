import { useApp } from "../AppContext";

function UsageNote() {
    const { usage } = useApp();

    if (!usage?.warn) return null;

    const reset = new Date(usage.resets_at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    const message =
        usage.remaining === 0
            ? `Daily limit reached. It resets at ${reset}.`
            : `${usage.remaining} AI message${usage.remaining === 1 ? "" : "s"} left today.`;

    return (
        <p className={usage.remaining === 0 ? "usage-note hit" : "usage-note"} role="status">
            {message}
            {usage.guest && " Create an account for more."}
        </p>
    );
}

export default UsageNote;
