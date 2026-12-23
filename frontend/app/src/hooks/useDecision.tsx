import { useState } from 'react'
import Modal from '../components/Modal'

interface Decision {
    title: string
    message: string
    initial?: string
    resolve: (value: string | null) => void
}

export function useDecision() {
    const [decision, setDecision] = useState<Decision | null>(null)
    const [value, setValue] = useState('')
    const ask = (title: string, message: string, initial?: string) => new Promise<string | null>(resolve => {
        setValue(initial ?? '')
        setDecision({ title, message, initial, resolve })
    })
    const finish = (result: string | null) => {
        decision?.resolve(result)
        setDecision(null)
    }
    const dialog = decision && <Modal title={decision.title} onClose={() => finish(null)}>
        <form onSubmit={event => { event.preventDefault(); finish(decision.initial !== undefined ? value.trim() : 'confirmed') }}>
            <p className="mt-4 whitespace-pre-line text-sm text-slate-700">{decision.message}</p>
            {decision.initial !== undefined && <input aria-label={decision.title} className="mt-3 w-full rounded border p-2" required value={value} onChange={event => setValue(event.target.value)} />}
            <div className="mt-4 flex justify-end gap-2">
                <button type="button" className="rounded border px-3 py-2" onClick={() => finish(null)}>Hủy</button>
                <button type="submit" className="rounded bg-sky-600 px-3 py-2 text-white" disabled={decision.initial !== undefined && !value.trim()}>Xác nhận</button>
            </div>
        </form>
    </Modal>
    return { ask, dialog }
}
