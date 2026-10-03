import { useEffect, useMemo } from 'react';
import { MapContainer, TileLayer, Polyline, CircleMarker, Tooltip, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { toman, num } from '../../components/common/ui';

const T = {
  primary: '#2563EB',
  accent: '#06B6D4',
  driver: '#F59E0B',
  border: '#293442',
};

function FitBounds({ positions }) {
  const map = useMap();
  useEffect(() => {
    if (positions.length) map.fitBounds(positions, { padding: [50, 50] });
  }, [positions, map]);
  return null;
}

export default function RoutePreviewMap({ origin, destination, driverDestinations = [], positions, height = 420 }) {
  const o = useMemo(() => [origin.latitude, origin.longitude], [origin]);
  const d = useMemo(() => [destination.latitude, destination.longitude], [destination]);
  const line = useMemo(() => (positions?.length ? positions : [o, d]), [positions, o, d]);

  return (
    <div dir="ltr" style={{ height, borderRadius: 14, overflow: 'hidden', isolation: 'isolate', border: `1px solid ${T.border}`, boxShadow: '0 8px 32px rgba(0,0,0,0.15)' }}>
      <style>{`
        .leaflet-tile-pane { filter: saturate(0.3) brightness(1.05) contrast(1.1); }
        .leaflet-control-zoom { display: none !important; }
        .leaflet-control-attribution {
          background: rgba(255, 255, 255, 0.9) !important;
          color: #94A3B8 !important;
          font-size: 10px !important;
          border-radius: 4px 0 0 0;
        }
        .driver-tooltip {
          background: #1C2530 !important;
          color: #F8FAFC !important;
          border: 1px solid #293442 !important;
          border-radius: 10px !important;
          padding: 10px 12px !important;
          box-shadow: 0 8px 24px rgba(0,0,0,0.4) !important;
          font-family: inherit !important;
          min-width: 160px;
        }
        .driver-tooltip::before {
          border-top-color: #1C2530 !important;
        }
        .driver-tooltip-header {
          display: flex;
          align-items: center;
          gap: 6px;
          margin-bottom: 8px;
          padding-bottom: 8px;
          border-bottom: 1px solid #293442;
        }
        .driver-tooltip-number {
          background: #F59E0B;
          color: #fff;
          width: 22px;
          height: 22px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          font-weight: 700;
        }
        .driver-tooltip-title {
          font-size: 12px;
          font-weight: 600;
          color: #94A3B8;
        }
        .driver-tooltip-price {
          font-size: 16px;
          font-weight: 800;
          color: #F8FAFC;
          margin-bottom: 4px;
        }
        .driver-tooltip-discount {
          display: inline-block;
          background: rgba(6, 182, 212, 0.15);
          color: #06B6D4;
          padding: 2px 8px;
          border-radius: 6px;
          font-size: 11px;
          font-weight: 700;
        }
      `}</style>

      <MapContainer center={o} zoom={13} style={{ height: '100%', width: '100%', background: '#f8f9fa' }}>
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        />

        <Polyline positions={line} pathOptions={{ color: '#ffffff', weight: 8, opacity: 0.9, lineCap: 'round', lineJoin: 'round' }} />
        <Polyline positions={line} pathOptions={{ color: T.primary, weight: 4, opacity: 1, lineCap: 'round', lineJoin: 'round' }} />

        <CircleMarker center={o} radius={10} pathOptions={{ color: '#ffffff', weight: 3, fillColor: T.primary, fillOpacity: 1 }}>
          <Tooltip direction="top" offset={[0, -10]} opacity={1}>مبدأ</Tooltip>
        </CircleMarker>

        <CircleMarker center={d} radius={10} pathOptions={{ color: '#ffffff', weight: 3, fillColor: T.accent, fillOpacity: 1 }}>
          <Tooltip direction="top" offset={[0, -10]} opacity={1}>مقصد شما</Tooltip>
        </CircleMarker>

        {/* مارکرهای مقصد رانندگان با اطلاعات کامل */}
        {driverDestinations.map((driver, index) => (
          <CircleMarker
            key={driver.id || index}
            center={[driver.latitude, driver.longitude]}
            radius={10}
            pathOptions={{
              color: '#ffffff',
              weight: 3,
              fillColor: T.driver,
              fillOpacity: 1,
            }}
          >
            <Tooltip direction="top" offset={[0, -12]} opacity={1} className="driver-tooltip" permanent={false}>
              <div className="driver-tooltip-header">
                <div className="driver-tooltip-number">{index + 1}</div>
                <div className="driver-tooltip-title">راننده #{index + 1}</div>
              </div>
              <div className="driver-tooltip-price">{toman(Math.round(Number(driver.price)))}</div>
              {driver.discount > 0 && (
                <span className="driver-tooltip-discount">{num(driver.discount)}٪ تخفیف</span>
              )}
            </Tooltip>
          </CircleMarker>
        ))}

        <FitBounds positions={line} />
      </MapContainer>
    </div>
  );
}