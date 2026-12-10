function Plate() {
    return (
        <svg className="plate" viewBox="0 0 480 400" role="img" aria-label="An open book with one highlighted line pointing to its page number">
            <defs>
                <pattern id="plate-grid" width="24" height="24" patternUnits="userSpaceOnUse">
                    <path d="M24 0H0V24" fill="none" stroke="#cdbf9f" strokeWidth="1" />
                </pattern>
                <pattern id="plate-ticks" width="60" height="10" patternUnits="userSpaceOnUse">
                    <path d="M0.5 0V10M10.5 0V5M20.5 0V5M30.5 0V5M40.5 0V5M50.5 0V5" stroke="#1a2130" strokeWidth="1" />
                </pattern>
            </defs>
            <rect x="4" y="4" width="472" height="392" fill="#f9f4e6" stroke="#1a2130" strokeWidth="2" />
            <rect x="5" y="5" width="470" height="390" fill="url(#plate-grid)" />

            <circle cx="318" cy="160" r="92" fill="#c8461f" stroke="#1a2130" strokeWidth="2" />
            <ellipse cx="240" cy="205" rx="208" ry="60" fill="none" stroke="#1a2130" strokeWidth="1.5" transform="rotate(-16 240 205)" />
            <ellipse cx="240" cy="205" rx="168" ry="44" fill="none" stroke="#1a2130" strokeWidth="1.5" strokeDasharray="6 5" transform="rotate(-16 240 205)" />
            <rect x="60" y="214" width="18" height="18" fill="#dfa423" stroke="#1a2130" strokeWidth="2" />
            <circle cx="420" cy="112" r="9" fill="#1c6a72" stroke="#1a2130" strokeWidth="2" />

            <path d="M104 262L240 284V366L104 344Z M376 262L240 284V366L376 344Z" fill="#1a2130" transform="translate(7 7)" />
            <path d="M104 262L240 284V366L104 344Z" fill="#f9f4e6" stroke="#1a2130" strokeWidth="2" strokeLinejoin="round" />
            <path d="M376 262L240 284V366L376 344Z" fill="#f9f4e6" stroke="#1a2130" strokeWidth="2" strokeLinejoin="round" />
            <path d="M122 284L222 300M122 301L222 317M122 318L222 334" stroke="#1a2130" strokeWidth="2" />
            <path d="M258 300L358 284M258 317L358 301" stroke="#1a2130" strokeWidth="2" />
            <path d="M256 330L316 320L316 332L256 342Z" fill="#dfa423" stroke="#1a2130" strokeWidth="1.5" />
            <path d="M258 334L312 326" stroke="#1a2130" strokeWidth="2" />

            <path d="M316 326L372 312L372 228" fill="none" stroke="#1a2130" strokeWidth="1.5" />
            <circle cx="316" cy="326" r="3.5" fill="#1a2130" />
            <rect x="316" y="196" width="140" height="32" fill="#1a2130" />
            <text x="328" y="217" fill="#efe7d3" fontFamily="Space Mono, monospace" fontSize="14" fontWeight="700">notes.pdf  p.14</text>

            <text x="22" y="34" fill="#1a2130" fontFamily="Space Mono, monospace" fontSize="12" fontWeight="700" letterSpacing="1.5">FIG. 1</text>
            <text x="22" y="52" fill="#5d6475" fontFamily="Space Mono, monospace" fontSize="11" letterSpacing="1">THE ANSWER, WITH ITS SOURCE</text>
            <rect x="4" y="378" width="472" height="18" fill="#efe7d3" stroke="#1a2130" strokeWidth="2" />
            <rect x="5" y="379" width="470" height="10" fill="url(#plate-ticks)" />
        </svg>
    );
}

export default Plate;
