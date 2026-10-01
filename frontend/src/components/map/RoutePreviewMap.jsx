import { useEffect, useMemo } from 'react';
import { MapContainer, TileLayer, Polyline, CircleMarker, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

const T = {
  primary: '#2563EB',   // آبی اصلی همسو (مبدأ)
  accent: '#06B6D4',    // فیروزه‌ای همسو (مقصد)
  border: '#293442',
};

function FitBounds({ positions }) {
  const map = useMap();
  useEffect(() => {
    if (positions.length) map.fitBounds(positions, { padding: [50, 50] });
  }, [positions, map]);
  return null;
}

export default function RoutePreviewMap({ origin, destination, positions, height = 420 }) {
  const o = useMemo(() => [origin.latitude, origin.longitude], [origin]);
  const d = useMemo(() => [destination.latitude, destination.longitude], [destination]);
  const line = useMemo(() => (positions?.length ? positions : [o, d]), [positions, o, d]);

  return (
    <div
      dir="ltr"
      style={{
        height,
        borderRadius: 14,
        overflow: 'hidden',
        isolation: 'isolate',
        border: `1px solid ${T.border}`,
        boxShadow: '0 8px 32px rgba(0,0,0,0.15)',
      }}
    >
      <style>{`
        .leaflet-tile-pane {
          filter: saturate(0.3) brightness(1.05) contrast(1.1);
        }
        .leaflet-control-zoom { display: none !important; }
        .leaflet-control-attribution {
          background: rgba(255, 255, 255, 0.9) !important;
          color: #94A3B8 !important;
          font-size: 10px !important;
          border-radius: 4px 0 0 0;
        }
      `}</style>

      <MapContainer
        center={o}
        zoom={13}
        style={{ height: '100%', width: '100%', background: '#f8f9fa' }}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        />

        {/* لایه زیرین: حاشیه سفید ضخیم برای خوانایی مسیر (تکنیک اپل مپ) */}
        <Polyline
          positions={line}
          pathOptions={{
            color: '#ffffff',
            weight: 8,
            opacity: 0.9,
            lineCap: 'round',
            lineJoin: 'round',
          }}
        />

        {/* لایه رویی: رنگ آبی اصلی برند همسو */}
        <Polyline
          positions={line}
          pathOptions={{
            color: T.primary,
            weight: 4,
            opacity: 1,
            lineCap: 'round',
            lineJoin: 'round',
          }}
        />

        {/* مارکر مبدأ: آبی اصلی همسو */}
        <CircleMarker
          center={o}
          radius={10}
          pathOptions={{
            color: '#ffffff',
            weight: 3,
            fillColor: T.primary,
            fillOpacity: 1,
          }}
        />

        {/* مارکر مقصد: فیروزه‌ای اکسنت همسو */}
        <CircleMarker
          center={d}
          radius={10}
          pathOptions={{
            color: '#ffffff',
            weight: 3,
            fillColor: T.accent,
            fillOpacity: 1,
          }}
        />

        <FitBounds positions={line} />
      </MapContainer>
    </div>
  );
}