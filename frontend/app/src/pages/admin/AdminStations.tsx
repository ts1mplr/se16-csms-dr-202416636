import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/api'
import { errorMessage } from '@/api/client'
import type { Connector, ConnectorStatus, Station } from '@/api/types'
import { useToast } from '@/components/Toast'
import { ConnectorBadge, Empty, ErrorBox, Field, Loading, Modal } from '@/components/ui'
import { formatMoney } from '@/lib/format'

type StationModal = { mode: 'create' } | { mode: 'edit'; station: Station } | null
type ConnectorModal = { mode: 'add'; stationId: number } | { mode: 'edit'; connector: Connector } | null

function StationForm({ modal, onClose }: { modal: NonNullable<StationModal>; onClose: () => void }) {
  const qc = useQueryClient()
  const toast = useToast()
  const editing = modal.mode === 'edit' ? modal.station : null

  const [name, setName] = useState(editing?.station_name ?? '')
  const [location, setLocation] = useState(editing?.location_name ?? '')
  const [lat, setLat] = useState(String(editing?.latitude ?? ''))
  const [lng, setLng] = useState(String(editing?.longitude ?? ''))
  const [count, setCount] = useState('2')
  const [price, setPrice] = useState('3858')

  const save = useMutation({
    mutationFn: () => {
      const base = {
        station_name: name.trim(),
        location_name: location.trim(),
        latitude: Number(lat),
        longitude: Number(lng),
      }
      if (editing) return api.stations.update(editing.station_id, base)
      return api.stations.create({
        ...base,
        connectors: Array.from({ length: Number(count) }, () => ({ price_per_kwh: Number(price) })),
      })
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['stations'] })
      toast.success(editing ? 'Đã cập nhật trạm' : 'Đã tạo trạm')
      onClose()
    },
    onError: (err) => toast.error(errorMessage(err)),
  })

  function submit(e: FormEvent) {
    e.preventDefault()
    save.mutate()
  }

  return (
    <Modal title={editing ? 'Sửa trạm sạc' : 'Thêm trạm sạc'} onClose={onClose}>
      <form onSubmit={submit} className="form">
        <Field label="Tên trụ">
          <input value={name} onChange={(e) => setName(e.target.value)} required maxLength={150} />
        </Field>
        <Field label="Địa chỉ">
          <input value={location} onChange={(e) => setLocation(e.target.value)} required maxLength={255} />
        </Field>
        <div className="grid-2">
          <Field label="Vĩ độ">
            <input type="number" step="any" min={-90} max={90} value={lat} onChange={(e) => setLat(e.target.value)} required />
          </Field>
          <Field label="Kinh độ">
            <input type="number" step="any" min={-180} max={180} value={lng} onChange={(e) => setLng(e.target.value)} required />
          </Field>
        </div>
        {!editing && (
          <div className="grid-2">
            <Field label="Số súng ban đầu">
              <input type="number" min={0} max={20} value={count} onChange={(e) => setCount(e.target.value)} required />
            </Field>
            <Field label="Đơn giá (VND/kWh)">
              <input type="number" min={0} step={1} value={price} onChange={(e) => setPrice(e.target.value)} required />
            </Field>
          </div>
        )}
        <div className="row gap end">
          <button type="button" className="btn btn-ghost" onClick={onClose}>
            Huỷ
          </button>
          <button className="btn btn-primary" disabled={save.isPending}>
            {save.isPending ? 'Đang lưu…' : 'Lưu'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

function ConnectorForm({ modal, onClose }: { modal: NonNullable<ConnectorModal>; onClose: () => void }) {
  const qc = useQueryClient()
  const toast = useToast()
  const editing = modal.mode === 'edit' ? modal.connector : null

  const [price, setPrice] = useState(String(editing?.price_per_kwh ?? '3858'))
  const [status, setStatus] = useState<ConnectorStatus>(
    editing && editing.status !== 'Charging' ? editing.status : 'Available',
  )

  const save = useMutation({
    mutationFn: () => {
      const data = { price_per_kwh: Number(price), status }
      return editing
        ? api.connectors.update(editing.connector_id, data)
        : api.stations.addConnector((modal as { stationId: number }).stationId, data)
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['stations'] })
      toast.success('Đã lưu súng sạc')
      onClose()
    },
    onError: (err) => toast.error(errorMessage(err)),
  })

  return (
    <Modal title={editing ? 'Sửa súng sạc' : 'Thêm súng sạc'} onClose={onClose}>
      <form
        className="form"
        onSubmit={(e) => {
          e.preventDefault()
          save.mutate()
        }}
      >
        <Field label="Đơn giá (VND/kWh)">
          <input type="number" min={0} step={1} value={price} onChange={(e) => setPrice(e.target.value)} required />
        </Field>
        <Field label="Trạng thái">
          <select value={status} onChange={(e) => setStatus(e.target.value as ConnectorStatus)}>
            <option value="Available">Sẵn sàng</option>
            <option value="Maintenance">Bảo trì</option>
          </select>
        </Field>
        <div className="row gap end">
          <button type="button" className="btn btn-ghost" onClick={onClose}>
            Huỷ
          </button>
          <button className="btn btn-primary" disabled={save.isPending}>
            {save.isPending ? 'Đang lưu…' : 'Lưu'}
          </button>
        </div>
      </form>
    </Modal>
  )
}

export function AdminStations() {
  const qc = useQueryClient()
  const toast = useToast()
  const [stationModal, setStationModal] = useState<StationModal>(null)
  const [connectorModal, setConnectorModal] = useState<ConnectorModal>(null)

  const stations = useQuery({
    queryKey: ['stations', 'admin'],
    queryFn: () => api.stations.list(),
    refetchInterval: 10_000,
  })

  const onError = (err: unknown) => toast.error(errorMessage(err))
  const refresh = () => qc.invalidateQueries({ queryKey: ['stations'] })

  const removeStation = useMutation({
    mutationFn: (id: number) => api.stations.remove(id),
    onSuccess: () => {
      toast.success('Đã xoá trạm')
      return refresh()
    },
    onError,
  })
  const removeConnector = useMutation({
    mutationFn: (id: number) => api.connectors.remove(id),
    onSuccess: () => {
      toast.success('Đã xoá súng sạc')
      return refresh()
    },
    onError,
  })

  if (stations.isPending) return <Loading />
  if (stations.isError) return <ErrorBox error={stations.error} />

  return (
    <div>
      <div className="row between">
        <h3>{stations.data.length} trạm sạc</h3>
        <button className="btn btn-primary" onClick={() => setStationModal({ mode: 'create' })}>
          + Thêm trạm
        </button>
      </div>

      {stations.data.length === 0 && <Empty>Chưa có trạm sạc nào.</Empty>}

      {stations.data.map((s) => (
        <div key={s.station_id} className="card">
          <div className="row between wrap">
            <div>
              <strong>{s.station_name}</strong>
              <div className="muted small">
                {s.location_name} · {s.latitude.toFixed(5)}, {s.longitude.toFixed(5)}
              </div>
            </div>
            <div className="row gap">
              <button className="btn btn-ghost" onClick={() => setConnectorModal({ mode: 'add', stationId: s.station_id })}>
                + Súng
              </button>
              <button className="btn btn-ghost" onClick={() => setStationModal({ mode: 'edit', station: s })}>
                Sửa
              </button>
              <button
                className="btn btn-ghost danger"
                onClick={() => confirm(`Xoá trạm "${s.station_name}"?`) && removeStation.mutate(s.station_id)}
              >
                Xoá
              </button>
            </div>
          </div>
          {s.connectors.length > 0 && (
            <table className="inner">
              <tbody>
                {s.connectors.map((c, i) => (
                  <tr key={c.connector_id}>
                    <td>Súng #{i + 1}</td>
                    <td>
                      <ConnectorBadge status={c.status} />
                    </td>
                    <td>{formatMoney(c.price_per_kwh)}/kWh</td>
                    <td className="right">
                      <button
                        className="btn btn-ghost small"
                        disabled={c.status === 'Charging'}
                        onClick={() => setConnectorModal({ mode: 'edit', connector: c })}
                      >
                        Sửa
                      </button>
                      <button
                        className="btn btn-ghost small danger"
                        disabled={c.status === 'Charging'}
                        onClick={() => confirm('Xoá súng sạc này?') && removeConnector.mutate(c.connector_id)}
                      >
                        Xoá
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ))}

      {stationModal && <StationForm modal={stationModal} onClose={() => setStationModal(null)} />}
      {connectorModal && <ConnectorForm modal={connectorModal} onClose={() => setConnectorModal(null)} />}
    </div>
  )
}
