import { useEffect, useState } from 'react';
import { activateSos } from '../../services/safety/safetyApi';
import { getErrorMessage } from '../../services/api/client';
import { useRealtimeEvent } from '../../hooks/useRealtime';
import { T, FONT, btn } from '../common/ui';

const CSS = `
@keyframes sos-pulse{0%{box-shadow:0 0 0 0 rgba(239,68,68,.55)}100%{box-shadow:0 0 0 16px rgba(239,68,68,0)}}
@keyframes sos-fade{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes sos-blink{0%,100%{opacity:1}50%{opacity:.35}}
.sos-fab{animation:sos-pulse 2s ease-out infinite}
.sos-pop{animation:sos-fade .25s ease both}
.sos-dot{animation:sos-blink 1s ease-in-out infinite}
.sos-root button:not(:disabled):active{transform:scale(.97)}
@media (prefers-reduced-motion:reduce){.sos-fab,.sos-pop,.sos-dot{animation:none}}
`;

const key = (tripId) => `hamsuo:sos:${tripId}`;
const load = (tripId) => {
  try { return localStorage.getItem(key(tripId)); } catch { return null; }
};
const save = (tripId, id) => {
  try { localStorage.setItem(key(tripId), id); } catch { /* ignore */ }
};
const clear = (tripId) => {
  try { localStorage.removeItem(key(tripId)); } catch { /* ignore */ }
};

// موقعیت فعلی؛ اگر نشد یا رد شد null (SOS بدون موقعیت هم ثبت می‌شود)
function getLocation() {
  return new Promise((resolve) => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ type: 'Point', coordinates: [p.coords.longitude, p.coords.latitude] }),
      () => resolve(null),
      { enableHighAccuracy: true, timeout: 4000, maximumAge: 10000 }
    );
  });
}

export default function SosButton({ tripId }) {
  const [sosId, setSosId] = useState(() => load(tripId));
  const [phase, setPhase] = useState(() => (load(tripId) ? 'active' : 'idle')); // idle | confirm | active | resolved
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useRealtimeEvent('sos.resolved', (payload) => {
    if (sosId && payload?.sos_id && payload.sos_id !== sosId) return;
    if (phase !== 'active') return;
    clear(tripId);
    setSosId(null);
    setPhase('resolved');
  });

  useEffect(() => {
    if (phase !== 'resolved') return;
    const t = setTimeout(() => setPhase('idle'), 6000);
    return () => clearTimeout(t);
  }, [phase]);

  async function send() {
    setBusy(true);
    setError('');
    try {
      const location = await getLocation();
      const sos = await activateSos({ tripId, note: note.trim(), location });
      save(tripId, sos.id);
      setSosId(sos.id);
      setNote('');
      setPhase('active');
    } catch (e) {
      setError(getErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const pill = (bg, border, color) => ({
    position: 'fixed',
    top: 12,
    left: 12,
    right: 12,
    zIndex: 2000,
    margin: '0 auto',
    maxWidth: 420,
    boxSizing: 'border-box',
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '10px 14px',
    borderRadius: 14,
    background: bg,
    border: `1px solid ${border}`,
    color,
    fontFamily: FONT,
    fontSize: 13,
    lineHeight: 1.7,
  });

  return (
    <div dir="rtl" className="sos-root">
      <style>{CSS}</style>

      {phase === 'idle' && (
        <button
          className="sos-fab"
          onClick={() => setPhase('confirm')}
          aria-label="اعلام وضعیت اضطراری"
          style={{
            position: 'fixed',
            top: 12,
            left: 12,
            zIndex: 2000,
            width: 52,
            height: 52,
            borderRadius: '50%',
            border: '2px solid rgba(255,255,255,.85)',
            background: T.danger,
            color: '#fff',
            fontFamily: FONT,
            fontSize: 14,
            fontWeight: 800,
            cursor: 'pointer',
          }}
        >
          SOS
        </button>
      )}

      {phase === 'active' && (
        <div className="sos-pop" style={pill('rgba(239,68,68,.16)', `${T.danger}88`, '#FCA5A5')}>
          <span className="sos-dot" style={{ width: 10, height: 10, borderRadius: '50%', background: T.danger, flex: 'none' }} />
          SOS فعال است؛ تیم پشتیبانی همسو مطلع شد.
        </div>
      )}

      {phase === 'resolved' && (
        <div className="sos-pop" style={pill('rgba(34,197,94,.16)', `${T.success}88`, '#4ADE80')}>
          وضعیت اضطراری توسط پشتیبانی بسته شد.
        </div>
      )}

      {phase === 'confirm' && (
        <div
          onClick={() => !busy && setPhase('idle')}
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 3000,
            background: 'rgba(0,0,0,.6)',
            display: 'grid',
            placeItems: 'center',
            padding: 16,
            fontFamily: FONT,
          }}
        >
          <div
            className="sos-pop"
            onClick={(e) => e.stopPropagation()}
            style={{
              width: '100%',
              maxWidth: 400,
              boxSizing: 'border-box',
              background: T.surface,
              border: `1px solid ${T.border}`,
              borderRadius: 20,
              padding: 20,
              display: 'grid',
              gap: 14,
              color: T.text,
              textAlign: 'right',
            }}
          >
            <b style={{ fontSize: 18, color: '#FCA5A5' }}>اعلام وضعیت اضطراری</b>
            <span style={{ fontSize: 13, color: T.textSecondary, lineHeight: 1.9 }}>
              با تأیید، پیام فوری و موقعیتت برای تیم پشتیبانی همسو ارسال می‌شود. فقط در شرایط خطر از این گزینه استفاده کن.
            </span>

            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              maxLength={300}
              rows={3}
              placeholder="توضیح کوتاه (اختیاری)"
              style={{
                width: '100%',
                boxSizing: 'border-box',
                resize: 'none',
                padding: '10px 12px',
                borderRadius: 12,
                border: `1px solid ${T.border}`,
                background: T.bg,
                color: T.text,
                fontFamily: FONT,
                fontSize: 14,
              }}
            />

            {error && <span style={{ color: T.danger, fontSize: 13 }}>{error}</span>}

            <button onClick={send} disabled={busy} style={{ ...btn(T.danger, '#fff', busy), width: '100%' }}>
              {busy ? 'در حال ارسال...' : 'فعال‌سازی SOS'}
            </button>
            <button
              onClick={() => setPhase('idle')}
              disabled={busy}
              style={{ ...btn(T.surface2, T.text, busy), width: '100%' }}
            >
              انصراف
            </button>
          </div>
        </div>
      )}
    </div>
  );
}