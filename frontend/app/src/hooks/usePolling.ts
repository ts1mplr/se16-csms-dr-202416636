import { useEffect } from 'react'

export function usePolling(
    callback: () => void | Promise<void>,
    intervalMs = 5000,
    enabled = true,
): void {
    useEffect(() => {
        if (!enabled) return
        let cancelled = false

        const run = () => {
            if (!cancelled) {
                void callback()
            }
        }

        run()
        const timer = window.setInterval(() => {
            if (document.visibilityState === 'visible') {
                run()
            }
        }, intervalMs)

        return () => {
            cancelled = true
            window.clearInterval(timer)
        }
    }, [callback, intervalMs, enabled])
}
