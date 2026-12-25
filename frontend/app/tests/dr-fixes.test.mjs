import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const srcDir = path.resolve(__dirname, '../src')

function loadFormatHelpers() {
    const formatSrc = fs.readFileSync(path.join(srcDir, 'lib/format.ts'), 'utf8')
    const slice = formatSrc.slice(formatSrc.indexOf('export const RESERVATION_STATUS_LABEL'))
    const jsCode = slice
        .replace(/export\s+/g, '')
        .replace(/:\s*Record<string,\s*string>/g, '')
        .replace(/\(status:\s*string\):\s*string/g, '(status)')
        .replace(/:\s*\{[^}]+\}\[\]/g, '')
        .replace(/\(date:\s*Date\):\s*Date/g, '(date)')
    const exports = {}
    new Function(
        'exports',
        `${jsCode}
        exports.RESERVATION_STATUS_LABEL = RESERVATION_STATUS_LABEL;
        exports.reservationStatusLabel = reservationStatusLabel;
        exports.nextBookingWindow = nextBookingWindow;
        exports.roundUpToNextHalfHour = roundUpToNextHalfHour;`,
    )(exports)
    return exports
}

test('DR-F02: AdminPage uses shared reservationStatusLabel for all 5 statuses', () => {
    const { reservationStatusLabel } = loadFormatHelpers()
    const adminSrc = fs.readFileSync(path.join(srcDir, 'pages/AdminPage.tsx'), 'utf8')
    assert.match(adminSrc, /reservationStatusLabel\(reservation\.status\)/)
    assert.doesNotMatch(adminSrc, /reservation\.status === 'booked' \? 'Đang giữ chỗ' : 'Đã đóng'/)

    assert.equal(reservationStatusLabel('booked'), 'Đang giữ chỗ')
    assert.equal(reservationStatusLabel('closed'), 'Đã đóng')
    assert.equal(reservationStatusLabel('cancelled'), 'Đã hủy')
    assert.equal(reservationStatusLabel('no_show'), 'Không đến sạc (mất cọc)')
    assert.equal(reservationStatusLabel('fault'), 'Sự cố')
    assert.equal(reservationStatusLabel('unknown_state'), 'unknown_state')
})

test('DR-F03: nextBookingWindow avoids overlapping unsorted reservations', () => {
    const { nextBookingWindow } = loadFormatHelpers()
    const now = Date.parse('2030-01-01T08:00:00Z')
    const unsorted = [
        { start_time: '2030-01-01T10:00:00Z', end_time: '2030-01-01T11:00:00Z' },
        { start_time: '2030-01-01T09:30:00Z', end_time: '2030-01-01T10:00:00Z' },
    ]
    const win = nextBookingWindow(unsorted, now)
    assert.equal(win.start.toISOString(), '2030-01-01T11:00:00.000Z')
    assert.equal(win.end.toISOString(), '2030-01-01T12:00:00.000Z')
    const overlaps = unsorted.some(
        (slot) =>
            win.start.getTime() < Date.parse(slot.end_time) &&
            win.end.getTime() > Date.parse(slot.start_time),
    )
    assert.equal(overlaps, false)
})

test('DR-F03: nextBookingWindow preserves sorted slot gap behavior', () => {
    const { nextBookingWindow } = loadFormatHelpers()
    const now = Date.parse('2030-01-01T08:00:00Z')
    const slots = [
        { start_time: '2030-01-01T09:30:00Z', end_time: '2030-01-01T10:00:00Z' },
        { start_time: '2030-01-01T10:20:00Z', end_time: '2030-01-01T11:00:00Z' },
    ]
    const { start, end } = nextBookingWindow(slots, now)
    assert.equal(start.toISOString(), '2030-01-01T10:00:00.000Z')
    assert.equal(end.toISOString(), '2030-01-01T10:20:00.000Z')
})
