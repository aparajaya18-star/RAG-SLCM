const books = [
    { y: 150, x: 18, w: 176, color: "#c8461f", band: 120 },
    { y: 118, x: 36, w: 150, color: "#1c6a72" },
    { y: 86, x: 12, w: 164, color: "#dfa423", band: 84 },
    { y: 54, x: 40, w: 128, color: "#1a2130" },
];

function BookStack({ width = 200 }) {
    return (
        <svg width={width} viewBox="0 0 220 196" aria-hidden="true">
            <circle cx="162" cy="48" r="30" fill="#c8461f" />
            <ellipse cx="110" cy="64" rx="104" ry="26" fill="none" stroke="#1a2130" strokeWidth="1.5" strokeDasharray="5 4" transform="rotate(-14 110 64)" />
            {books.map((book) => (
                <g key={book.y}>
                    <rect x={book.x + 5} y={book.y + 5} width={book.w} height="28" fill="#1a2130" />
                    <rect x={book.x} y={book.y} width={book.w} height="28" fill={book.color} stroke="#1a2130" strokeWidth="2" />
                    <rect x={book.x + book.w - 16} y={book.y + 5} width="9" height="18" fill="#efe7d3" stroke="#1a2130" strokeWidth="1.5" />
                    {book.band && <rect x={book.x + book.band} y={book.y} width="6" height="28" fill="#efe7d3" stroke="#1a2130" strokeWidth="1.5" />}
                </g>
            ))}
        </svg>
    );
}

export default BookStack;
