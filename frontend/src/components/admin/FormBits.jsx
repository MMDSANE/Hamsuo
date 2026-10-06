import React from 'react';
import { T, FONT } from '../common/ui';

// استایل CSS اختصاصی برای ترانزیشن‌ها، چک‌باکس سفارشی و اکتیو شدن کارت
const CSS = `
.custom-card {
  transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), 
              box-shadow 0.2s cubic-bezier(0.16, 1, 0.3, 1), 
              border-color 0.2s ease;
}
.custom-card:hover {
  border-color: ${T.borderHover || `${T.primary}40`} !important;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.04) !important;
}

.custom-checkbox {
  appearance: none;
  -webkit-appearance: none;
  width: 18px;
  height: 18px;
  border: 1.5px solid ${T.border};
  border-radius: 5px;
  background: ${T.surface};
  cursor: pointer;
  display: grid;
  place-content: center;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  flex-shrink: 0;
}

.custom-checkbox:hover {
  border-color: ${T.primary};
  background: ${T.primary}08;
}

.custom-checkbox:checked {
  background: ${T.primary};
  border-color: ${T.primary};
  box-shadow: 0 2px 8px ${T.primary}40;
}

.custom-checkbox:checked::before {
  content: "";
  width: 5px;
  height: 9px;
  border: solid #ffffff;
  border-width: 0 2px 2px 0;
  transform: rotate(45deg) translate(-1px, -1px);
}

.field-container {
  transition: all 0.15s ease;
}
.field-container:focus-within label span:first-child {
  color: ${T.primary};
}
`;

// ۱. استایل کارت (پشتیبانی کاملاً همگام با همان شیء قبلی)
export const cardStyle = {
  background: T.surface,
  border: `1px solid ${T.border}`,
  borderRadius: 16,
  padding: 20,
  display: 'grid',
  gap: 16,
  boxShadow: '0 2px 10px rgba(0, 0, 0, 0.02)',
};

// ۲. کامپوننت فیلد ورودی (با تایپوگرافی تمیز و پشتیبانی از فوکوس)
export function Field({ label, hint, children }) {
  return (
    <>
      <style>{CSS}</style>
      <div className="field-container" style={{ display: 'grid', gap: 6 }}>
        <label style={{ display: 'grid', gap: 6, fontSize: 13, fontFamily: FONT }}>
          {label && (
            <span style={{
              color: T.textSecondary,
              fontSize: 12.5,
              fontWeight: 600,
              transition: 'color 0.2s ease',
              display: 'flex',
              alignItems: 'center',
              gap: 4
            }}>
              {label}
            </span>
          )}
          {children}
        </label>
        {hint && (
          <span style={{
            color: T.textSecondary,
            fontSize: 11.5,
            lineHeight: 1.6,
            opacity: 0.85,
            paddingRight: 2
          }}>
            {hint}
          </span>
        )}
      </div>
    </>
  );
}

// ۳. کامپوننت چک‌‌باکس (چک‌باکس مدرن سفارشی با حفظ عملکرد دقیق input)
export function Check({ checked, onChange, children }) {
  return (
    <>
      <style>{CSS}</style>
      <label style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        fontSize: 13,
        fontWeight: 500,
        color: T.text,
        cursor: 'pointer',
        userSelect: 'none',
        fontFamily: FONT
      }}>
        <input
          type="checkbox"
          className="custom-checkbox"
          checked={checked}
          onChange={(e) => onChange(e.target.checked)}
        />
        <span style={{ lineHeight: 1.4 }}>{children}</span>
      </label>
    </>
  );
}