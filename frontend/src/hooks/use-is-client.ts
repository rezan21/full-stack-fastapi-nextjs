import { useSyncExternalStore } from "react"

const subscribe = () => () => {}

// Tells whether the component renders in the browser, so a value that differs between server and browser can wait for it.
export function useIsClient() {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  )
}
