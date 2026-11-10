import { formatToman } from '../../utils/money';

// Hamsuo Design System — Dark-first tokens + shared styles

export const T = {
  bg: '#0B0F14',
  surface: '#151B23',
  surface2: '#1C2530',
  border: '#293442',

  primary: '#2563EB',
  primaryHover: '#3B82F6',
  accent: '#06B6D4',
  accentSoft: '#164E63',

  text: '#F8FAFC',
  textSecondary: '#94A3B8',
  textMuted: '#64748B',

  success: '#22C55E',
  warning: '#F59E0B',
  danger: '#EF4444',
};

export const FONT =
  "'Vazirmatn', 'Vazir', system-ui, -apple-system, 'Segoe UI', Tahoma, sans-serif";

export const page = {
  maxWidth: 560,
  margin: '0 auto',
  padding: 16,
  display: 'grid',
  gap: 12,
  color: T.text,
};

export const card = {
  background: T.surface,
  color: T.text,
  borderRadius: 14,
  padding: 16,
  display: 'grid',
  gap: 10,
  border: `1px solid ${T.border}`,
};

export const field = {
  minHeight: 48,
  padding: '0 14px',
  borderRadius: 12,
  border: `1px solid ${T.border}`,
  background: T.surface,
  color: T.text,
  width: '100%',
  boxSizing: 'border-box',
  fontFamily: 'inherit',
  fontSize: 14,
};

// شیشه‌ای شناور روی نقشه
export const glass = {
  background: 'rgba(21, 27, 35, 0.92)',
  backdropFilter: 'blur(8px)',
  WebkitBackdropFilter: 'blur(8px)',
  border: `1px solid ${T.border}`,
  borderRadius: 12,
};

// Bottom Sheet
export const sheet = {
  position: 'relative',
  zIndex: 30,
  marginTop: -16,
  background: T.surface,
  borderTop: `1px solid ${T.border}`,
  borderRadius: '20px 20px 0 0',
  padding: '8px 16px calc(16px + env(safe-area-inset-bottom, 0px))',
  display: 'grid',
  gap: 12,
  boxShadow: '0 -8px 24px rgba(0,0,0,0.35)',
  maxHeight: '58%',
  overflowY: 'auto',
};

export const grabber = {
  width: 36,
  height: 4,
  borderRadius: 2,
  background: T.border,
  justifySelf: 'center',
  margin: '4px 0 2px',
};

// رنگ‌های قدیمی (light) خودکار به معادل Hamsuo تبدیل می‌شن
// تا کامپوننت‌هایی مثل IntentWaiting هم بدون تغییر هماهنگ بشن.
const LEGACY_BG = {
  '#e2e8f0': T.surface2,
  '#16a34a': T.primary,
  '#2563eb': T.primary,
  '#dc2626': T.danger,
};
const LEGACY_TEXT = { '#111': T.text, '#111111': T.text, '#000': T.text };
const norm = (c) => String(c).toLowerCase();

export const btn = (bg = T.primary, color = '#fff', disabled = false) => {
  const background = LEGACY_BG[norm(bg)] || bg;
  const text = LEGACY_TEXT[norm(color)] || color;
  const secondary = background === T.surface2;
  return {
    minHeight: 48,
    padding: '0 18px',
    borderRadius: 12,
    border: secondary ? `1px solid ${T.border}` : '1px solid transparent',
    fontFamily: 'inherit',
    fontSize: 15,
    fontWeight: 700,
    cursor: disabled ? 'not-allowed' : 'pointer',
    opacity: disabled ? 0.45 : 1,
    background,
    color: text,
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    transition: 'opacity .15s, transform .1s',
  };
};

export const num = (n, opts) => Number(n).toLocaleString('fa-IR', opts);
export const toman = formatToman;