import { useCallback, useEffect, useRef } from 'react';

// Returns a stable function identity that always calls the latest version of
// `callback`. Useful for debounced/throttled work that must read fresh values
// without re-arming timers on every render.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function useCallbackRef<T extends (...args: any[]) => any>(callback: T): T {
  const ref = useRef(callback);
  useEffect(() => {
    ref.current = callback;
  });
  return useCallback(((...args) => ref.current(...args)) as T, []);
}
