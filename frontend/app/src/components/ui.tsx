import { useEffect, type ReactNode } from 'react'
import type { ConnectorStatus } from '@/api/types'
import { errorMessage } from '@/api/client'

const STATUS_LABEL: Record<ConnectorStatus, string> = {
  Available: 'Sẵn sàng',
  Charging: 'Đang sạc',
  Maintenance: 'Bảo trì',
}

export function ConnectorBadge({ status }: { status: ConnectorStatus }) {
  return <span className={`badge badge-${status.toLowerCase()}`}>{STATUS_LABEL[status]}</span>
}

export function Loading({ text = 'Đang tải…' }: { text?: string }) {
  return <div className="state-box">{text}</div>
}

export function ErrorBox({ error }: { error: unknown }) {
  return <div className="alert alert-error">{errorMessage(error)}</div>
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="state-box muted">{children}</div>
}

export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small className="muted">{hint}</small>}
    </label>
  )
}

export function Modal({
  title,
  onClose,
  children,
}: {
  title: string
  onClose: () => void
  children: ReactNode
}) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="modal-backdrop" onMouseDown={onClose}>
      <div className="modal" role="dialog" aria-modal="true" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>{title}</h3>
          <button className="btn btn-ghost" onClick={onClose} aria-label="Đóng">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  )
}
