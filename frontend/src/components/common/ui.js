export const page = { maxWidth: 560, margin: '0 auto', padding: 16, display: 'grid', gap: 12 };

export const card = {
  background: '#fff',
  color: '#111',
  borderRadius: 12,
  padding: 16,
  display: 'grid',
  gap: 10,
  border: '1px solid #e2e8f0',
};

export const field = {
  padding: '10px 12px',
  borderRadius: 10,
  border: '1px solid #cbd5e1',
  background: '#fff',
  color: '#111',
  width: '100%',
  boxSizing: 'border-box',
};

export const btn = (bg = '#2563eb', color = '#fff', disabled = false) => ({
  padding: '12px 16px',
  borderRadius: 10,
  border: 0,
  fontWeight: 700,
  cursor: disabled ? 'not-allowed' : 'pointer',
  opacity: disabled ? 0.5 : 1,
  background: bg,
  color,
});

export const toman = (n) => `${Number(n).toLocaleString('fa-IR')} تومان`;