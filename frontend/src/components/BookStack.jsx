const books = [
    { y: 150, x: 20, w: 170, color: "#f2736a", ribbon: 120 },
    { y: 118, x: 36, w: 150, color: "#8b7bd0" },
    { y: 86, x: 14, w: 160, color: "#6fc4a2" },
    { y: 54, x: 40, w: 130, color: "#f6c85f", ribbon: 70 },
];

function BookStack({ width = 200 }) {
    return (
        <svg width={width} viewBox="0 0 220 190" aria-hidden="true">
            {books.map((book) => (
                <g key={book.y}>
                    <rect x={book.x} y={book.y} width={book.w} height="28" rx="6" fill={book.color} />
                    <rect x={book.x + 12} y={book.y + 10} width={book.w * 0.35} height="4" rx="2" fill="#fff" opacity="0.6" />
                    <rect x={book.x + book.w - 14} y={book.y + 4} width="10" height="20" rx="2" fill="#fff8ea" />
                    {book.ribbon && (
                        <path
                            d={`M${book.x + book.ribbon} ${book.y}v34l6-6 6 6v-34z`}
                            fill="#fff"
                            opacity="0.85"
                        />
                    )}
                </g>
            ))}
        </svg>
    );
}

export default BookStack;