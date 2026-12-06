export function formatDate(value) {
    const date = new Date(value.endsWith("Z") ? value : `${value}Z`);
    return date.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}