import React, { useEffect, useMemo } from 'react';
import 'leaflet/dist/leaflet.css';
import { CircleMarker, MapContainer, Polygon, Polyline, TileLayer, useMap, useMapEvents } from 'react-leaflet';
import { Trash2, Undo2, MapPin, MousePointerClick } from 'lucide-react';
import { T, FONT } from '../common/ui';

const CENTER = [35.6892, 51.389];

const CSS = `
.leaflet-container {
  font-family: ${FONT} !important;
  background: ${T.bg} !important;
}

.map-floating-bar {
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}

.map-control-btn {
  transition: all 0.15s ease;
}
.map-control-btn:hover:not(:disabled) {
  background: ${T.surface2 || 'rgba(255,255,255,0.15)'} !important;
  transform: translateY(-1px);
}
.map-control-btn:active:not(:disabled) {
  transform: translateY(0);
}
`;

/**
 * تابع مرتب‌سازی نقاط بر اساس زاویه قطبی نسبت به مرکز گرانش (Centroid)
 * این کار باعث می‌شه نقاط به ترتیب ساعت‌گرد چیده بشن و هیچ خطی همدیگه رو قطع نکنه.
 */
function sortPointsClockwise(pts) {
  if (!pts || pts.length < 3) return pts;

  // محاسبه مرکز نقاط
  const center = pts.reduce(
    (acc, p) => [acc[0] + p[0] / pts.length, acc[1] + p[1] / pts.length],
    [0, 0]
  );

  // مرتب‌سازی بر اساس آتانژانت ۲ (زاویه هر نقطه نسبت به مرکز)
  return [...pts].sort((a, b) => {
    const angleA = Math.atan2(a[0] - center[0], a[1] - center[1]);
    const angleB = Math.atan2(b[0] - center[0], b[1] - center[1]);
    return angleA - angleB;
  });
}

function Clicker({ onAdd, disabled }) {
  useMapEvents({
    click(e) {
      if (!disabled) onAdd([e.latlng.lat, e.latlng.lng]);
    },
  });
  return null;
}

function FitOnce({ rings }) {
  const map = useMap();
  useEffect(() => {
    const all = rings.flat();
    if (all.length >= 2) map.fitBounds(all, { padding: [35, 35], maxZoom: 15 });
  }, []);
  return null;
}

function FlyTo({ target }) {
  const map = useMap();
  useEffect(() => {
    if (target) map.flyTo([target.lat, target.lng], 15);
  }, [target, map]);
  return null;
}

export default function RegionDrawMap({ points = [], onChange, rings = [], readOnly = false, height = 380, flyTo }) {
  // مرتب‌سازی نقاط جهت جلوگیری از تقاطع خطوط و ایجاد شکل‌های ساعت‌شنی
  const sortedPoints = useMemo(() => sortPointsClockwise(points), [points]);

  const shown = readOnly ? rings : [sortedPoints];

  const handleUndo = (e) => {
    e.stopPropagation();
    if (!readOnly && points.length > 0 && onChange) {
      onChange(points.slice(0, -1));
    }
  };

  const handleClear = (e) => {
    e.stopPropagation();
    if (!readOnly && points.length > 0 && onChange) {
      onChange([]);
    }
  };

  return (
    <>
      <style>{CSS}</style>
      <div
        dir="ltr"
        style={{
          height,
          borderRadius: 16,
          overflow: 'hidden',
          isolation: 'isolate',
          border: `1px solid ${T.border}`,
          position: 'relative',
          boxShadow: '0 4px 20px rgba(0, 0, 0, 0.04)',
        }}
      >
        <MapContainer center={CENTER} zoom={12} style={{ height: '100%', width: '100%' }} scrollWheelZoom>
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <FitOnce rings={shown} />
          <FlyTo target={flyTo} />
          <Clicker onAdd={(p) => onChange([...points, p])} disabled={readOnly} />

          {/* رسم چندضلعی یا خطوط */}
          {shown.map((r, i) => {
            if (r.length === 2) {
              return (
                <Polyline
                  key={`line-${i}`}
                  positions={r}
                  pathOptions={{
                    color: T.accent || T.primary,
                    weight: 2.5,
                    dashArray: readOnly ? null : '6, 6',
                  }}
                />
              );
            }
            if (r.length >= 3) {
              return (
                <Polygon
                  key={`poly-${i}`}
                  positions={r}
                  pathOptions={{
                    color: T.accent || T.primary,
                    weight: 2.5,
                    fillColor: T.accent || T.primary,
                    fillOpacity: 0.18,
                    dashArray: readOnly ? null : '6, 6',
                  }}
                />
              );
            }
            return null;
          })}

          {/* رسم مارکرهای روی نقاط */}
          {!readOnly &&
            points.map((p, i) => {
              const isFirst = i === 0;
              const isLast = i === points.length - 1;
              return (
                <CircleMarker
                  key={i}
                  center={p}
                  radius={isLast ? 7.5 : isFirst ? 6.5 : 5}
                  pathOptions={{
                    color: '#ffffff',
                    weight: 2.5,
                    fillColor: isFirst ? (T.success || '#10b981') : (T.accent || T.primary),
                    fillOpacity: 1,
                  }}
                />
              );
            })}
        </MapContainer>

        {/* نوار شناور راهنما */}
        <div
          dir="rtl"
          className="map-floating-bar"
          style={{
            position: 'absolute',
            top: 12,
            right: 12,
            left: 12,
            zIndex: 1000,
            pointerEvents: 'none',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 8,
          }}
        >
          <div
            style={{
              pointerEvents: 'auto',
              background: T.surface ? `${T.surface}EE` : 'rgba(18, 24, 38, 0.85)',
              border: `1px solid ${T.border}`,
              padding: '6px 12px',
              borderRadius: 10,
              fontSize: 12,
              fontWeight: 600,
              color: T.text,
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
            }}
          >
            <MapPin size={14} style={{ color: T.accent || T.primary }} />
            {readOnly ? (
              <span>نمایش محدوده جغرافیایی</span>
            ) : (
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <MousePointerClick size={13} style={{ opacity: 0.7 }} />
                {points.length === 0
                  ? 'جهت رسم محدوده روی نقشه کلیک کنید'
                  : `${points.length} نقطه ثبت شده`}
              </span>
            )}
          </div>

          {!readOnly && points.length > 0 && (
            <div style={{ pointerEvents: 'auto', display: 'flex', gap: 6 }}>
              <button
                onClick={handleUndo}
                title="حذف آخرین نقطه"
                className="map-control-btn"
                style={{
                  background: T.surface ? `${T.surface}EE` : 'rgba(18, 24, 38, 0.85)',
                  border: `1px solid ${T.border}`,
                  color: T.text,
                  padding: '6px 10px',
                  borderRadius: 9,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4,
                  fontSize: 11.5,
                  fontWeight: 600,
                }}
              >
                <Undo2 size={13} />
                حذف اخیر
              </button>
              <button
                onClick={handleClear}
                title="پاکسازی همه"
                className="map-control-btn"
                style={{
                  background: T.surface ? `${T.surface}EE` : 'rgba(18, 24, 38, 0.85)',
                  border: `1px solid ${T.danger}40`,
                  color: T.danger || '#ef4444',
                  padding: '6px 10px',
                  borderRadius: 9,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4,
                  fontSize: 11.5,
                  fontWeight: 600,
                }}
              >
                <Trash2 size={13} />
                پاک‌سازی
              </button>
            </div>
          )}
        </div>
      </div>
    </>
  );
}