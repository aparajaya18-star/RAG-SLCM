function UsageGauge({ usage }) {
    const percent = Math.min(100, Math.round((usage.used / usage.limit) * 100));

    return (
        <div className="gauge-wrap">
            <div className="gauge-head">
                <span>Today</span>
                <span className={usage.warn ? "gauge-count warn" : "gauge-count"}>
                    {usage.used} / {usage.limit}
                </span>
            </div>
            <div
                className={usage.warn ? "gauge warn" : "gauge"}
                role="meter"
                aria-label="AI messages used today"
                aria-valuemin={0}
                aria-valuemax={usage.limit}
                aria-valuenow={usage.used}
            >
                <div className="gauge-fill" style={{ width: `${percent}%` }} />
            </div>
        </div>
    );
}

export default UsageGauge;
