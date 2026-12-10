function Logo({ size = 36 }) {
    return (
        <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
            <rect x="1" y="1" width="30" height="30" fill="#efe7d3" stroke="#1a2130" strokeWidth="2" />
            <circle cx="21" cy="11" r="5" fill="#c8461f" />
            <path d="M4 17L16 20V28L4 25Z" fill="#1a2130" />
            <path d="M28 17L16 20V28L28 25Z" fill="#1c6a72" />
        </svg>
    );
}

export default Logo;
