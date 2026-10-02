import { useCallback, useEffect, useState } from 'react';
import { useAuthStore } from '../../services/auth/authStore';
import { getMyIntent } from '../../services/driver/driverApi';
import { getErrorMessage } from '../../services/api/client';
import IntentCreateFlow from '../../components/driver/IntentCreateFlow';
import IntentWaiting from '../../components/driver/IntentWaiting';
import { T, FONT, glass, btn } from '../../components/common/ui';

// CSS مشترک لِی‌اوت (موبایل + دسکتاپ) برای IntentCreateFlow و IntentWaiting
const CSS = `
.hm-root{min-height:100vh;min-height:100dvh;background:${T.bg};color:${T.text};font-family:${FONT}}
.hm-shell{position:relative;height:100vh;height:100dvh;max-width:480px;margin:0 auto;overflow:hidden;background:${T.bg}}
@media (min-width:520px){.hm-shell{border-inline:1px solid ${T.border}}}

.hm-topbar{position:absolute;z-index:40;top:0;left:0;right:0;pointer-events:none;
  padding:calc(8px + env(safe-area-inset-top, 0px)) 12px 0;display:flex;align-items:center;justify-content:space-between}
.hm-topbar > *{pointer-events:auto}

.hm-toasts{position:absolute;z-index:40;left:12px;right:12px;top:calc(116px + env(safe-area-inset-top, 0px));display:grid;gap:8px}

.hm-center{height:100%;display:grid;place-content:center;justify-items:center;gap:12px;color:${T.textSecondary};font-size:14px}
.hm-spin{width:28px;height:28px;border-radius:50%;border:3px solid ${T.border};border-top-color:${T.accent};animation:hm-rot .8s linear infinite}
@keyframes hm-rot{to{transform:rotate(360deg)}}

/* ── نقشه + Sheet (مشترک) ── */
.hm-flow{position:relative;display:flex;flex-direction:column;height:100%}
.hm-map{position:relative;flex:1;min-height:0;background:${T.bg}}
.hm-map-fill{position:absolute;inset:0}
.hm-map-fill > div{border-radius:0!important;border:0!important;box-shadow:none!important}
.hm-map-fill > div > div[dir="rtl"]{bottom:28px!important}

.hm-search{position:absolute;z-index:20;left:12px;right:12px;top:calc(60px + env(safe-area-inset-top, 0px))}
.hm-search input{width:100%;box-sizing:border-box;height:48px;padding:0 14px;border-radius:12px;
  background:rgba(21,27,35,.96)!important;border:1px solid ${T.border}!important;color:${T.text}!important;
  font:inherit;font-size:14px}

.hm-range{-webkit-appearance:none;appearance:none;width:100%;height:6px;border-radius:3px;outline:none;margin:10px 0 4px}
.hm-range::-webkit-slider-thumb{-webkit-appearance:none;width:26px;height:26px;border-radius:50%;
  background:${T.text};border:5px solid ${T.primary};cursor:pointer;box-shadow:0 0 0 4px rgba(6,182,212,.18)}
.hm-range::-moz-range-thumb{width:16px;height:16px;border-radius:50%;
  background:${T.text};border:5px solid ${T.primary};cursor:pointer}

@keyframes hm-pulse{50%{opacity:.45}}
.hm-skel{background:${T.surface2};border-radius:12px;animation:hm-pulse 1.2s ease-in-out infinite}

/* ── دسکتاپ: نقشه تمام‌صفحه + پنل شناور ── */
@media (min-width:900px){
  .hm-shell{max-width:none;border:0}
  .hm-topbar{padding-inline:20px}
  .hm-map{position:absolute;inset:0;flex:none}
  .hm-sheet{position:absolute!important;top:auto!important;bottom:20px!important;right:20px!important;
    width:400px;box-sizing:border-box;margin:0!important;max-height:calc(100% - 100px)!important;
    border:1px solid ${T.border}!important;border-radius:20px!important;
    box-shadow:0 12px 40px rgba(0,0,0,.45)!important}
  .hm-grabber{display:none}
  .hm-map-fill > div > div[dir="rtl"]{right:440px!important;left:20px!important;bottom:20px!important}
  .hm-search{left:20px;right:auto;width:380px;top:68px}
  .hm-toasts{left:auto;right:20px;width:400px;top:68px}
}

.hm-root input{outline:none}
.hm-root input::placeholder{color:${T.textMuted}}
.hm-root input:not([type=range]):focus{border-color:${T.accent}!important;box-shadow:0 0 0 3px rgba(6,182,212,.18)}
.hm-root button:not(:disabled):active{transform:scale(.98)}
`;

export default function DriverHome() {
  const logout = useAuthStore((s) => s.logout);
  const [loading, setLoading] = useState(true);
  const [intent, setIntent] = useState(null);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setIntent(await getMyIntent());
    } catch (e) {
      if (e.response?.status === 404) setIntent(null);
      else setError(getErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div dir="rtl" className="hm-root">
      <style>{CSS}</style>

      <div className="hm-shell">
        {/* Top Bar شناور */}
        <div className="hm-topbar">
          <div
            style={{
              ...glass,
              display: 'flex',
              alignItems: 'center',
              gap: 8,
              height: 40,
              padding: '0 14px',
              fontSize: 14,
              fontWeight: 700,
            }}
          >
            <span style={{ width: 8, height: 8, borderRadius: '50%', background: T.accent }} />
            پنل راننده
          </div>

          <button
            onClick={logout}
            aria-label="خروج"
            style={{
              ...glass,
              height: 40,
              padding: '0 12px',
              color: T.textSecondary,
              fontFamily: 'inherit',
              fontSize: 13,
              fontWeight: 600,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
              <polyline points="16 17 21 12 16 7" />
              <line x1="21" y1="12" x2="9" y2="12" />
            </svg>
            خروج
          </button>
        </div>

        {/* پیام‌ها */}
        {(notice || error) && (
          <div className="hm-toasts">
            {notice && (
              <div
                style={{
                  background: 'rgba(245,158,11,.12)',
                  border: `1px solid ${T.warning}66`,
                  color: '#FCD34D',
                  borderRadius: 12,
                  padding: '10px 12px',
                  fontSize: 13,
                  lineHeight: 1.7,
                }}
              >
                {notice}
              </div>
            )}
            {error && (
              <div
                role="alert"
                style={{
                  background: 'rgba(239,68,68,.12)',
                  border: `1px solid ${T.danger}66`,
                  color: '#FCA5A5',
                  borderRadius: 12,
                  padding: '10px 12px',
                  fontSize: 13,
                  lineHeight: 1.7,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 10,
                }}
              >
                <span>{error}</span>
                <button onClick={load} style={{ ...btn(T.surface2, T.text), minHeight: 34, padding: '0 12px', fontSize: 13 }}>
                  تلاش دوباره
                </button>
              </div>
            )}
          </div>
        )}

        {/* محتوا */}
        {loading ? (
          <div className="hm-center">
            <div className="hm-spin" />
            در حال بارگذاری...
          </div>
        ) : intent ? (
          <IntentWaiting
            intent={intent}
            onUpdate={setIntent}
            onGone={(msg) => {
              setNotice(msg);
              setIntent(null);
            }}
          />
        ) : (
          <IntentCreateFlow
            onCreated={(created) => {
              setNotice('');
              setIntent(created);
            }}
          />
        )}
      </div>
    </div>
  );
}