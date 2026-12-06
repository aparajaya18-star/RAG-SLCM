function Logo({ size = 36 }) {
    return (
        <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
            <rect x="2" y="5" width="28" height="22" rx="5" fill="#fff" stroke="#8b7bd0" strokeWidth="2" />
            <path d="M16 6V26" stroke="#8b7bd0" strokeWidth="2" />
            <rect x="5" y="11" width="8" height="4" rx="2" fill="#f6c85f" />
            <path
                d="M5 19H13M19 12H27M19 17H27M19 22H25"
                stroke="#8b7bd0"
                strokeWidth="1.6"
                strokeLinecap="round"
            />
        </svg>
    );
}

export default Logo;