import { useEffect, useMemo } from 'react';
import { MapContainer, TileLayer, Polyline, Marker, Circle, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { T } from '../common/ui';

const clean = (s) => String(s).replace(/[&<>"']/g, '');

const pinIcon = (color, label) =>
  L.divIcon({
    className: '',
    iconSize: [0, 0],
    iconAnchor: [0, 0],
    html: `<div style="position:absolute;left:0;top:0;transform:translate(-50%,-100%);display:grid;justify-items:center;pointer-events:none;filter:drop-shadow(0 3px 6px rgba(0,0,0,.35))">
      <span style="background:${color};color:#fff;font:700 12px/1 Vazirmatn,system-ui,sans-serif;padding:4px 10px;border-radius:8px;margin-bottom:4px;white-space:nowrap">${clean(label)}</span>
      <svg width="28" height="37" viewBox="0 0 32 42"><path d="M16 0C7.163 0 0 7.163 0 16c0 11.7 16 26 16 26s16-14.3 16-26C32 7.163 24.837 0 16 0z" fill="${color}"/><circle cx="16" cy="16" r="6" fill="#fff"/></svg>
    </div>`,
  });

function Fit({ points, positions, fitKey, circle }) {
  const map = useMap();
  useEffect(() => {
    const pts = [...points.map((p) => [p.latitude, p.longitude]), ...(positions || [])];
    // کل دایره‌ی محدوده‌ی پیاده شدن هم باید در کادر نقشه جا شود
    if (circle) pts.push(...circleCorners(circle));
    if (!pts.length) return;
    const desktop = typeof window !== 'undefined' && window.innerWidth >= 900;
    const t = setTimeout(() => {
      map.invalidateSize();
      if (pts.length === 1) {
        map.setView(pts[0], 15);
        return;
      }
      map.fitBounds(L.latLngBounds(pts), {
        paddingTopLeft: [40, 110],
        paddingBottomRight: desktop ? [460, 40] : [40, 70],
        maxZoom: 16,
      });
    }, 60);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, fitKey]);
  return null;
}

// چهار گوشه‌ی کادر دور دایره (تقریب متری ساده؛ فقط برای fitBounds)
function circleCorners({ center, radius }) {
  const dLat = radius / 111320;
  const dLng = radius / (111320 * Math.cos((center.latitude * Math.PI) / 180) || 1);
  return [
    [center.latitude + dLat, center.longitude + dLng],
    [center.latitude - dLat, center.longitude - dLng],
  ];
}

/**
 * circle: { center:{latitude,longitude}, radius (متر), label? } — محدوده‌ی پیاده شدن
 * markers: [{ point:{latitude,longitude}, color, label }]
 * positions: آرایه‌ی [lat,lng] مسیر (خروجی getRoute)
 */
export default function TripMap({ markers = [], positions, height = '100%', circle = null }) {
  const key = markers
    .map((m) => `${m.point.latitude},${m.point.longitude},${m.color},${m.label}`)
    .join('|');
  const icons = useMemo(
    () => markers.map((m) => pinIcon(m.color, m.label)),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [key]
  );
  const first = markers[0]?.point || { latitude: 35.6892, longitude: 51.389 };
  const fitKey = `${key}#${positions?.length || 0}#${circle ? `${circle.center.latitude},${circle.center.longitude},${circle.radius}` : ''}`;

  return (
    <div
      dir="ltr"
      className="hm-trip-map"
      style={{ height, width: '100%', position: 'relative', isolation: 'isolate', zIndex: 0 }}
    >
      <style>{`
        .hm-trip-map .leaflet-tile-pane{filter:saturate(.3) brightness(1.05) contrast(1.1)}
        .hm-trip-map .leaflet-control-zoom{display:none!important}
        .hm-trip-map .leaflet-control-attribution{background:rgba(255,255,255,.9)!important;color:${T.textSecondary}!important;
          font-size:10px!important;border-radius:4px 0 0 0;padding:2px 6px!important}
        .hm-trip-map .leaflet-control-attribution a{color:${T.primary}!important}
      `}</style>

      <MapContainer
        center={[first.latitude, first.longitude]}
        zoom={13}
        style={{ height: '100%', width: '100%', background: '#f8f9fa' }}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        />

        {positions?.length > 1 && (
          <>
            <Polyline positions={positions} pathOptions={{ color: '#fff', weight: 10, opacity: 0.95 }} />
            <Polyline positions={positions} pathOptions={{ color: T.primary, weight: 5, opacity: 1 }} />
          </>
        )}

        {circle && (
          <>
            {/* هاله‌ی بیرونی نرم */}
            <Circle
              center={[circle.center.latitude, circle.center.longitude]}
              radius={circle.radius * 1.12}
              pathOptions={{ stroke: false, fillColor: T.accent, fillOpacity: 0.07 }}
              interactive={false}
            />
            <Circle
              center={[circle.center.latitude, circle.center.longitude]}
              radius={circle.radius}
              pathOptions={{
                color: T.accent,
                weight: 2,
                opacity: 0.75,
                dashArray: '6 6',
                fillColor: T.accent,
                fillOpacity: 0.16,
              }}
              interactive={false}
            />
          </>
        )}

        {markers.map((m, i) => (
          <Marker key={`${m.label}-${i}`} position={[m.point.latitude, m.point.longitude]} icon={icons[i]} />
        ))}

        <Fit points={markers.map((m) => m.point)} positions={positions} fitKey={fitKey} circle={circle} />
      </MapContainer>
    </div>
  );
}