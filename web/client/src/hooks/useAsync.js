import { useEffect, useState } from 'react';

export default function useAsync(fn, deps) {
  const [state, setState] = useState({ status: 'loading', data: null, error: null });

  useEffect(() => {
    const ctrl = new AbortController();
    setState((s) => ({ ...s, status: 'loading', error: null }));
    fn(ctrl.signal)
      .then((data) => !ctrl.signal.aborted && setState({ status: 'success', data, error: null }))
      .catch((error) => {
        if (!ctrl.signal.aborted && error.name !== 'AbortError') setState({ status: 'error', data: null, error });
      });
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return state;
}
