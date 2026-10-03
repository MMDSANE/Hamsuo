// نقطه می‌تواند EWKT ("SRID=4326;POINT (lng lat)")، GeoJSON یا {latitude, longitude} باشد
export function parsePoint(p) {
    if (!p) return null;

    if (typeof p === 'string') {
        const m = p.match(
            /POINT\s*\(\s*(-?[\d.]+(?:e[-+]?\d+)?)\s+(-?[\d.]+(?:e[-+]?\d+)?)\s*\)/i
        );
        return m ? {latitude: Number(m[2]), longitude: Number(m[1])} : null;
    }

    if (Array.isArray(p.coordinates)) {
        return {latitude: Number(p.coordinates[1]), longitude: Number(p.coordinates[0])};
    }

    if (p.latitude != null && p.longitude != null) {
        return {latitude: Number(p.latitude), longitude: Number(p.longitude)};
    }

    return null;
}