import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'

export default function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
    const ref = useRef<HTMLDialogElement>(null)
    useEffect(() => {
        const dialog = ref.current
        dialog?.showModal()
        return () => dialog?.close()
    }, [])
    return (
        <dialog ref={ref} aria-label={title} onCancel={event => { event.preventDefault(); onClose() }}
            className="m-auto max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] max-w-md overflow-y-auto rounded-2xl bg-white p-6 shadow-xl backdrop:bg-slate-900/50">
            <div className="flex items-center justify-between gap-3">
                <h2 className="text-lg font-semibold">{title}</h2>
                <button type="button" onClick={onClose} aria-label="Đóng" className="rounded px-2 py-1 text-slate-500">✕</button>
            </div>
            {children}
        </dialog>
    )
}
