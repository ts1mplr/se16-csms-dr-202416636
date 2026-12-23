interface RouteStep {
    name: string
    distance_m: number
}

export function routeDisplaySteps(steps: RouteStep[], totalMeters: number): RouteStep[] {
    const grouped: RouteStep[] = []
    let leadingMeters = 0

    for (const step of steps) {
        const previous = grouped[grouped.length - 1]
        if (!step.name.trim() || step.name === 'Đường chưa có tên') {
            if (previous) previous.distance_m += step.distance_m
            else leadingMeters += step.distance_m
        } else if (previous?.name === step.name) {
            previous.distance_m += step.distance_m
        } else {
            grouped.push({ name: step.name, distance_m: leadingMeters + step.distance_m })
            leadingMeters = 0
        }
    }

    if (!grouped.length && totalMeters > 0) {
        grouped.push({ name: 'Tuyến ô tô', distance_m: totalMeters })
    }

    // Round cumulative distances so the individual displayed metres sum to the total.
    let cumulative = 0
    let displayed = 0
    return grouped.map((step, index) => {
        cumulative += step.distance_m
        const rounded = Math.round(index === grouped.length - 1 ? totalMeters : cumulative)
        const distance_m = rounded - displayed
        displayed = rounded
        return { name: step.name, distance_m }
    })
}

export function formatRouteDistance(meters: number): string {
    const rounded = Math.round(meters)
    return rounded >= 1000 ? new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 3, maximumFractionDigits: 3 }).format(rounded / 1000) + ' km' : rounded + ' m'
}
