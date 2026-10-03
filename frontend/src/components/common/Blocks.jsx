import { T, btn, num } from './ui';

export function Progress({ step, total = 3 }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
      {Array.from({ length: total }, (_, k) => k + 1).map((i) => (
        <span
          key={i}
          style={{
            flex: 1,
            height: 4,
            borderRadius: 2,
            background: i < step ? T.primary : i === step ? T.accent : T.border,
            transition: 'background .25s',
          }}
        />
      ))}
      <span style={{ fontSize: 12, color: T.textSecondary, marginInlineStart: 6, whiteSpace: 'nowrap' }}>
        {num(step)} از {num(total)}
      </span>
    </div>
  );
}

export function Tile({ label, children }) {
  return (
    <div
      style={{
        background: T.surface2,
        border: `1px solid ${T.border}`,
        borderRadius: 12,
        padding: '10px 12px',
        display: 'grid',
        gap: 4,
        alignContent: 'start',
      }}
    >
      <span style={{ fontSize: 12, color: T.textSecondary }}>{label}</span>
      {children}
    </div>
  );
}

export function Alert({ children, tone = 'danger' }) {
  const c = tone === 'danger' ? T.danger : T.warning;
  return (
    <div
      role={tone === 'danger' ? 'alert' : undefined}
      style={{
        background: tone === 'danger' ? 'rgba(239,68,68,.1)' : 'rgba(245,158,11,.1)',
        border: `1px solid ${c}55`,
        color: tone === 'danger' ? '#FCA5A5' : '#FCD34D',
        borderRadius: 12,
        padding: '10px 12px',
        fontSize: 13,
        lineHeight: 1.7,
      }}
    >
      {children}
    </div>
  );
}

export const Spinner = () => <span className="hm-btn-spin" aria-hidden="true" />;

export const dangerSoft = (disabled = false) => ({
  ...btn(T.surface2, '#FCA5A5', disabled),
  background: 'rgba(239,68,68,.1)',
  border: `1px solid ${T.danger}55`,
});

export function CancelConfirm({ question, yes = 'بله، لغو شود', no = 'انصراف', busy, onYes, onNo }) {
  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <span style={{ fontSize: 14, color: T.text, textAlign: 'center' }}>{question}</span>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
        <button onClick={onYes} disabled={busy} style={btn(T.danger, '#fff', busy)}>{yes}</button>
        <button onClick={onNo} disabled={busy} style={btn(T.surface2, T.text, busy)}>{no}</button>
      </div>
    </div>
  );
}