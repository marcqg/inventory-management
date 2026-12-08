// Guards against stale-response overwrite: when a loader is re-run (e.g. filters
// change quickly), only the most recently started request may write state.
// Usage: const id = begin(); await ...; if (!isCurrent(id)) return
export function useLatestRequest() {
  let latestRequestId = 0
  const begin = () => ++latestRequestId
  const isCurrent = (id) => id === latestRequestId
  return { begin, isCurrent }
}
