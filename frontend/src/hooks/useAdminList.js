import {useCallback, useEffect, useRef, useState} from 'react';
import {getErrorMessage} from '../services/api/client';

// fetcher باید یک تابع ثابت (سطح ماژول) باشد؛ params یک آبجکت ساده
export default function useAdminList(fetcher, params) {
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');
    const key = JSON.stringify(params);
    const reqId = useRef(0);

    const load = useCallback(
        async (silent = false) => {
            const id = ++reqId.current;
            if (!silent) setLoading(true);
            setError('');
            try {
                const res = await fetcher(JSON.parse(key));
                if (id === reqId.current) setData(res);
            } catch (e) {
                if (id === reqId.current) setError(getErrorMessage(e));
            } finally {
                if (id === reqId.current) setLoading(false);
            }
        },
        [fetcher, key]
    );

    useEffect(() => {
        load();
    }, [load]);

    // reload پایدار است تا هندلر Eventهای Realtime به نسخه‌ی کهنه نچسبد
    const loadRef = useRef(load);
    loadRef.current = load;
    const reload = useCallback(() => loadRef.current(true), []);

    return {data, loading, error, reload};
}