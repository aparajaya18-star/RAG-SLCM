const paths = {
    moon: "M20.5 14A8.7 8.7 0 0 1 10 3.5 8.7 8.7 0 1 0 20.5 14Z",
    sun: "M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5",
    logout: "M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5",
    home: "m3 10 9-7 9 7M5 9v12h5v-7h4v7h5V9",
    bin: "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7"
};
export default function Icon({name}) {
    return <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]}/></svg>;
}
