import { useCallback, useEffect, useState } from "react";

/** Run actions one at a time, and remember the last error. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : String(problem));
    } finally {
      setBusy(false);
    }
  }, []);

  return { busy, error, run };
}

/** Load data now, and again every two seconds while `isPending` says that work remains. */
export function useData<Data>(load: () => Promise<Data>, isPending: (data: Data) => boolean) {
  const [data, setData] = useState<Data | null>(null);
  const { error, run } = useAction();

  const refresh = useCallback(() => run(async () => setData(await load())), [load, run]);

  useEffect(() => {
    setData(null);
    void refresh();
  }, [refresh]);

  const pending = data !== null && isPending(data);
  useEffect(() => {
    if (!pending) return;
    const timer = setInterval(refresh, 2000);
    return () => clearInterval(timer);
  }, [pending, refresh]);

  return { data, error, refresh };
}
