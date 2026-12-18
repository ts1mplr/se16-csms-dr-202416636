import assert from 'node:assert/strict'
import test from 'node:test'

import { roundUpToNextHalfHour, toDateTimeInputValue } from '../src/lib/format.ts'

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
