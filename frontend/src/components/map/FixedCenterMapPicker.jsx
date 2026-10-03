import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, useMap, useMapEvents, CircleMarker } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { reverseGeocode } from '../../services/map/geo.js';

export const TEHRAN = {
  latitude: 35.69944,
  longitude: 51.33778,
};

const T = {
  primary: '#2563EB',   // آبی اصلی همسو
  accent: '#06B6D4',    // فیروزه‌ای همسو
  surface: '#151B23',
  border: '#293442',
  textPrimary: '#F8FAFC',
  textSecondary: '#94A3B8',
};



const originIcon = L.divIcon({
  className: '',
  iconSize: [22, 22],
  iconAnchor: [11, 11],
  html: `<div style="width:22px;height:22px;border-radius:50%;background:#22c55e;border:4px solid #fff;box-shadow:0 2px 10px rgba(34,197,94,.6)"></div>`,
});

const round = (n) => Number(n.toFixed(6));

function MapEvents({ onMoveStart, onSettle }) {
  const map = useMapEvents({
    movestart: onMoveStart,
    moveend: () => {
      const c = map.getCenter();
      onSettle({ latitude: round(c.lat), longitude: round(c.lng) });
    },
  });

  useEffect(() => {
    const c = map.getCenter();
    onSettle({ latitude: round(c.lat), longitude: round(c.lng) });
  }, []);

  return null;
}

function FlyTo({ target }) {
  const map = useMap();
  useEffect(() => {
    if (target) map.flyTo([target.latitude, target.longitude], 16, { duration: 0.8 });
  }, [target, map]);
  return null;
}

function FixMapSize() {
  const map = useMap();
  useEffect(() => {
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 100);
    return () => clearTimeout(timer);
  }, [map]);
  return null;
}

export default function FixedCenterMapPicker({
  initialCenter = TEHRAN,
  zoom = 14,
  target,
  onChange,
  height = 420,
  label = 'انتخاب',
  color = T.primary, // پیش‌فرض: آبی اصلی همسو
  origin = null,
}) {
  const [moving, setMoving] = useState(false);
  const [point, setPoint] = useState(null);
  const [address, setAddress] = useState('');

  const handleSettle = (p) => {
    setMoving(false);
    setPoint(p);
    onChange?.(p);
  };

  useEffect(() => {
    if (!point) return;
    setAddress('...');
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      reverseGeocode(point, ctrl.signal)
        .then(setAddress)
        .catch((e) => {
          if (e.name !== 'AbortError') setAddress('آدرس پیدا نشد');
        });
    }, 600);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [point]);

  return (
    <div
      dir="ltr"
      style={{
        position: 'relative',
        height,
        borderRadius: 14,
        overflow: 'hidden',
        isolation: 'isolate',
        border: `1px solid ${T.border}`,
        boxShadow: '0 8px 32px rgba(0,0,0,0.15)',
      }}
    >
      {/*
        جادوی اپتیمایزیشن نقشه روشن:
        saturate(0.3): حذف رنگ‌های جیغ سبز و زرد پیش‌فرض OSM
        brightness(1.05): روشن و مدرن نگه داشتن نقشه
        contrast(1.1): خوانایی بهتر خیابان‌ها
      */}
      <style>{`
        .leaflet-tile-pane {
          filter: saturate(0.3) brightness(1.05) contrast(1.1);
        }
        .leaflet-control-zoom { display: none !important; }
        .leaflet-control-attribution {
          background: rgba(255, 255, 255, 0.9) !important;
          color: #94A3B8 !important;
          font-size: 10px !important;
          backdrop-filter: blur(4px);
          border-radius: 4px 0 0 0;
          padding: 2px 6px !important;
        }
        .leaflet-control-attribution a { color: #2563EB !important; }
      `}</style>

      <MapContainer
        center={[initialCenter.latitude, initialCenter.longitude]}
        zoom={zoom}
        style={{ height: '100%', width: '100%', background: '#f8f9fa' }}
      >
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        />

        <FixMapSize />

        {/* مارکر مبدأ (اگر وجود داشت) با رنگ آبی اصلی همسو */}
        {origin && (
          <>
            <CircleMarker
              center={[origin.latitude, origin.longitude]}
              radius={14}
              pathOptions={{
                color: T.primary,
                weight: 2,
                fillColor: T.primary,
                fillOpacity: 0.15,
              }}
            />
            <CircleMarker
              center={[origin.latitude, origin.longitude]}
              radius={6}
              pathOptions={{
                color: '#fff',
                weight: 2.5,
                fillColor: T.primary,
                fillOpacity: 1,
              }}
            />
          </>
        )}

        <MapEvents onMoveStart={() => setMoving(true)} onSettle={handleSettle} />
        <FlyTo target={target} />
      </MapContainer>

      {/* سنجاق ثابت وسط نقشه */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '50%',
          zIndex: 1000,
          pointerEvents: 'none',
          transform: `translate(-50%, calc(-100% - ${moving ? 16 : 0}px))`,
          transition: 'transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1)',
          display: 'grid',
          justifyItems: 'center',
          filter: 'drop-shadow(0 4px 8px rgba(37, 99, 235, 0.3))',
        }}
      >
        <span
          style={{
            background: color,
            color: '#fff',
            fontSize: 12,
            fontWeight: 700,
            padding: '3px 10px',
            borderRadius: 8,
            marginBottom: 4,
            whiteSpace: 'nowrap',
            boxShadow: `0 2px 8px rgba(0,0,0,0.15)`,
          }}
        >
          {label}
        </span>
        <svg width="32" height="42" viewBox="0 0 32 42">
          <path
            d="M16 0C7.163 0 0 7.163 0 16c0 11.7 16 26 16 26s16-14.3 16-26C32 7.163 24.837 0 16 0z"
            fill={color}
          />
          <circle cx="16" cy="16" r="6" fill="#fff" />
        </svg>
      </div>

      {/* سایه‌ی زیر سنجاق */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '50%',
          width: 12,
          height: 4,
          marginLeft: -6,
          marginTop: -2,
          borderRadius: '50%',
          background: 'rgba(0,0,0,0.3)',
          filter: 'blur(2px)',
          zIndex: 999,
          pointerEvents: 'none',
          transition: 'all 0.2s ease',
          transform: moving ? 'scale(0.8)' : 'scale(1)',
        }}
      />

      {/* باکس آدرس شیشه‌ای */}
      <div
        dir="rtl"
        style={{
          position: 'absolute',
          left: 12,
          right: 12,
          bottom: 12,
          zIndex: 1000,
          background: 'rgba(21, 27, 35, 0.95)',
          backdropFilter: 'blur(8px)',
          WebkitBackdropFilter: 'blur(8px)',
          border: `1px solid ${T.border}`,
          borderRadius: 12,
          padding: '12px 14px',
          fontSize: 13,
          lineHeight: 1.6,
          color: T.textPrimary,
          boxShadow: '0 8px 24px rgba(0,0,0,0.2)',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          {address === '...' ? (
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke={T.textSecondary}
              strokeWidth="2"
              strokeLinecap="round"
              style={{ animation: 'spin 1s linear infinite' }}
            >
              <path d="M21 12a9 9 0 1 1-6.219-8.56" />
              <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
            </svg>
          ) : (
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke={color}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
          )}
          <span style={{ fontWeight: 500 }}>
            {address === '...' ? 'در حال دریافت آدرس...' : address || 'آدرس پیدا نشد'}
          </span>
        </div>

        {point && address !== '...' && (
          <div
            dir="ltr"
            style={{
              opacity: 0.5,
              fontSize: 11,
              marginTop: 6,
              fontFamily: 'ui-monospace, Consolas, monospace',
              color: T.textSecondary,
              borderTop: `1px solid rgba(255,255,255,0.1)`,
              paddingTop: 6,
            }}
          >
            {point.latitude}, {point.longitude}
          </div>
        )}
      </div>
    </div>
  );
}