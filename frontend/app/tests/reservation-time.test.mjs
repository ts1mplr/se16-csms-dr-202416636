import assert from 'node:assert/strict'
import test from 'node:test'

import { nextBookingWindow, roundUpToNextHalfHour, toDateTimeInputValue } from '../src/lib/format.ts'

test('chooses the next half-hour, including across midnight', () => {
    const examples = [
        ['2030-01-01T09:00:00', '2030-01-01T09:30'],
        ['2030-01-01T09:10:00', '2030-01-01T09:30'],
        ['2030-01-01T09:29:59', '2030-01-01T09:30'],
        ['2030-01-01T09:30:00', '2030-01-01T10:00'],
        ['2030-01-01T23:45:00', '2030-01-02T00:00'],
    ]
    for (const [input, expected] of examples) {
        assert.equal(toDateTimeInputValue(roundUpToNextHalfHour(new Date(input))), expected)
    }
})

test('proposes a valid booking window around existing reservations', () => {
    const now = Date.parse('2030-01-01T08:00:00')
    const slots = [{ start_time: '2030-01-01T09:30:00', end_time: '2030-01-01T10:00:00' },
        { start_time: '2030-01-01T10:20:00', end_time: '2030-01-01T11:00:00' }]
    const { start, end } = nextBookingWindow(slots, now)
    assert.equal(toDateTimeInputValue(start), '2030-01-01T10:00')
    assert.equal(toDateTimeInputValue(end), '2030-01-01T10:20')
})
