import { useCallback, useEffect, useState } from "react";

import { getAttempts } from "./api";

export function useAttempts(assessmentId) {
    const [attempts, setAttempts] = useState([]);

    const refresh = useCallback(
        () => getAttempts(assessmentId).then(setAttempts).catch(() => {}),
        [assessmentId]
    );

    useEffect(() => {
        refresh();
    }, [refresh]);

    return [attempts, refresh];
}