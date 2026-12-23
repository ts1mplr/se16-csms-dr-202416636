import assert from 'node:assert/strict'
import test from 'node:test'

import { formatRouteDistance, routeDisplaySteps } from '../src/lib/routeSteps.ts'

test('includes every unnamed segment in the adjacent named roads', () => {
    const steps = [
        { name: 'Đường chưa có tên', distance_m: 20.2 },
        { name: 'Đường A', distance_m: 200.2 },
        { name: 'Đường chưa có tên', distance_m: 10.2 },
        { name: 'Đường B', distance_m: 1000.6 },
        { name: 'Đường chưa có tên', distance_m: 5.4 },
    ]
    const total = steps.reduce((sum, step) => sum + step.distance_m, 0)
    const displayed = routeDisplaySteps(steps, total)
    assert.deepEqual(displayed, [
        { name: 'Đường A', distance_m: 231 },
        { name: 'Đường B', distance_m: 1006 },
    ])
    assert.equal(displayed.reduce((sum, step) => sum + step.distance_m, 0), Math.round(total))
    assert.equal(formatRouteDistance(total), '1,237 km')
})

test('keeps the distance for routes without named roads', () => {
    assert.deepEqual(routeDisplaySteps([{ name: 'Đường chưa có tên', distance_m: 45.7 }], 45.7),
        [{ name: 'Tuyến ô tô', distance_m: 46 }])
    assert.deepEqual(routeDisplaySteps([], 0), [])
})
