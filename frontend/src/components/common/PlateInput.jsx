import { useRef } from 'react';
import { T } from './ui';

export const EMPTY_PLATE = { p1: '', letter: '', p2: '', iran: '' };

export const PLATE_LETTERS = [
  'الف', 'ب', 'پ', 'ت', 'ث', 'ج', 'د', 'ز', 'س', 'ش', 'ص', 'ط',
  'ع', 'ف', 'ق', 'ک', 'گ', 'ل', 'م', 'ن', 'و', 'ه', 'ی',
];

export const isPlateComplete = (v) =>
  !!v && v.p1.length === 2 && !!v.letter && v.p2.length === 3 && v.iran.length === 2;

// ⬇️ فرمت خروجی برای ارسال به بک — اگر بک فرمت دیگه‌ای می‌خواد فقط همین خط رو عوض کن
export const plateToString = (v) =>
  isPlateComplete(v) ? `${v.p1} ${v.letter} ${v.p2} - ${v.iran}` : '';

const FA = '۰۱۲۳۴۵۶۷۸۹';
const AR = '٠١٢٣٤٥٦٧٨٩';
const faToEn = (s) =>
  String(s)
    .replace(/[۰-۹]/g, (d) => FA.indexOf(d))
    .replace(/[٠-٩]/g, (d) => AR.indexOf(d));
const toFa = (s) => String(s).replace(/\d/g, (d) => FA[d]);

const CSS = `
.hm-plate{direction:ltr;display:flex;height:70px;width:100%;max-width:380px;margin:0 auto;box-sizing:border-box;
  border-radius:12px;overflow:hidden;background:#F8FAFC;border:2px solid #1E293B;color:#0F172A}
.hm-plate-flag{width:36px;flex:none;background:${T.primary};display:grid;place-content:center;justify-items:center;gap:3px;color:#fff}
.hm-plate-flag .fl{width:16px;height:11px;border-radius:2px;overflow:hidden;display:grid;grid-template-rows:1fr 1fr 1fr;border:1px solid rgba(255,255,255,.5)}
.hm-plate-flag .fl i:nth-child(1){background:#22C55E}
.hm-plate-flag .fl i:nth-child(2){background:#fff}
.hm-plate-flag .fl i:nth-child(3){background:#EF4444}
.hm-plate-flag b{font-size:10px;letter-spacing:.5px;line-height:1}

.hm-plate-main{flex:1;display:flex;align-items:center;justify-content:center;gap:4px;padding:0 6px;min-width:0}
.hm-plate-iran{width:74px;flex:none;border-inline-start:2px solid #1E293B;display:grid;grid-template-rows:auto 1fr;justify-items:center;align-items:center;padding-top:5px}
.hm-plate-iran span{font-size:11px;font-weight:800;line-height:1}

.hm-plate input,.hm-plate select{font-family:inherit;font-weight:800;color:#0F172A;background:transparent;border:0;
  text-align:center;padding:0;margin:0;height:46px;border-radius:8px;outline:none;box-sizing:border-box;
  -webkit-appearance:none;appearance:none;text-align-last:center;min-width:0}
.hm-plate .c2{width:46px;font-size:28px}
.hm-plate .c3{width:62px;font-size:28px}
.hm-plate .cl{width:52px;font-size:24px;cursor:pointer}
.hm-plate .ci{width:50px;font-size:24px;height:38px}
.hm-plate input::placeholder{color:#CBD5E1;font-weight:700}
.hm-plate select.empty{color:#CBD5E1}
.hm-plate input:focus,.hm-plate select:focus{background:rgba(6,182,212,.14)!important;
  box-shadow:inset 0 -3px 0 ${T.accent}!important;border:0!important}
`;

export default function PlateInput({ value = EMPTY_PLATE, onChange, error }) {
  const refs = [useRef(null), useRef(null), useRef(null), useRef(null)];
  const set = (patch) => onChange({ ...value, ...patch });
  const focus = (i) => refs[i]?.current?.focus();

  const onDigits = (key, idx, max, { noZero }) => (e) => {
    let v = faToEn(e.target.value).replace(/\D/g, '');
    v = noZero ? v.replace(/0/g, '') : v.replace(/^0+/, '');
    v = v.slice(0, max);
    set({ [key]: v });
    if (v.length === max && idx < 3) focus(idx + 1);
  };

  const onBack = (idx, filled) => (e) => {
    if (e.key === 'Backspace' && !filled && idx > 0) {
      e.preventDefault();
      focus(idx - 1);
    }
  };

  const onPaste = (e) => {
    const text = faToEn(e.clipboardData.getData('text'))
      .replace(/ي/g, 'ی')
      .replace(/ك/g, 'ک');
    const m = text.match(/(\d{2})\s*([^\d\s\-–]+)\s*(\d{3})\D*(\d{2})/);
    if (!m) return;
    const letter = m[2] === 'ا' ? 'الف' : m[2];
    if (!PLATE_LETTERS.includes(letter)) return;
    if (/0/.test(m[1] + m[3]) || m[4].startsWith('0')) return;
    e.preventDefault();
    onChange({ p1: m[1], letter, p2: m[3], iran: m[4] });
  };

  const parts = [
    { label: '۲ رقم اول', ok: value.p1.length === 2 },
    { label: 'حرف', ok: !!value.letter },
    { label: '۳ رقم', ok: value.p2.length === 3 },
    { label: 'کد ایران', ok: value.iran.length === 2 },
  ];
  const complete = isPlateComplete(value);

  return (
    <div style={{ display: 'grid', gap: 10 }}>
      <style>{CSS}</style>

      <div className="hm-plate" onPaste={onPaste} role="group" aria-label="پلاک خودرو">
        <div className="hm-plate-flag" aria-hidden="true">
          <div className="fl"><i /><i /><i /></div>
          <b>IR</b>
        </div>

        <div className="hm-plate-main">
          <input
            ref={refs[0]}
            className="c2"
            inputMode="numeric"
            aria-label="دو رقم اول پلاک"
            placeholder="۱۲"
            value={toFa(value.p1)}
            onChange={onDigits('p1', 0, 2, { noZero: true })}
            onKeyDown={onBack(0, !!value.p1)}
          />
          <select
            ref={refs[1]}
            className={`cl${value.letter ? '' : ' empty'}`}
            aria-label="حرف پلاک"
            value={value.letter}
            onChange={(e) => {
              set({ letter: e.target.value });
              if (e.target.value) focus(2);
            }}
            onKeyDown={onBack(1, !!value.letter)}
          >
            <option value="">ب</option>
            {PLATE_LETTERS.map((l) => (
              <option key={l} value={l}>{l}</option>
            ))}
          </select>
          <input
            ref={refs[2]}
            className="c3"
            inputMode="numeric"
            aria-label="سه رقم پلاک"
            placeholder="۳۴۵"
            value={toFa(value.p2)}
            onChange={onDigits('p2', 2, 3, { noZero: true })}
            onKeyDown={onBack(2, !!value.p2)}
          />
        </div>

        <div className="hm-plate-iran">
          <span>ایران</span>
          <input
            ref={refs[3]}
            className="ci"
            inputMode="numeric"
            aria-label="کد ایران"
            placeholder="۶۷"
            value={toFa(value.iran)}
            onChange={onDigits('iran', 3, 2, { noZero: false })}
            onKeyDown={onBack(3, !!value.iran)}
          />
        </div>
      </div>

      {/* وضعیت هر بخش */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, justifyContent: 'center' }}>
        {parts.map((p) => (
          <span
            key={p.label}
            style={{
              fontSize: 12,
              padding: '3px 10px',
              borderRadius: 8,
              background: p.ok ? 'rgba(34,197,94,.14)' : T.surface2,
              color: p.ok ? '#4ADE80' : T.textMuted,
              border: `1px solid ${p.ok ? 'rgba(34,197,94,.35)' : T.border}`,
              transition: 'all .2s',
            }}
          >
            {p.ok ? '✓ ' : ''}{p.label}
          </span>
        ))}
      </div>

      {error ? (
        <span role="alert" style={{ fontSize: 13, color: '#FCA5A5', textAlign: 'center' }}>{error}</span>
      ) : (
        <span style={{ fontSize: 12, color: complete ? '#4ADE80' : T.textSecondary, textAlign: 'center' }}>
          {complete ? 'پلاک کامل است' : 'پلاک را همان‌طور که روی خودرو نوشته شده وارد کن (بدون رقم ۰)'}
        </span>
      )}
    </div>
  );
}