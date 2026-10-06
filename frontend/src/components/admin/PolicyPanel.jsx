import React, { useState } from 'react';
import { Sliders, Hash, Percent, Clock, MapPin } from 'lucide-react';
import { T, FONT } from '../common/ui';
import PolicySettingsSection from './PolicySettingsSection';
import DiscountCapsSection from './DiscountCapsSection';
import TimeWindowsSection from './TimeWindowsSection';
import RegionsSection from './RegionsSection';

const CSS = `
@keyframes section-fade-in {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
.tab-content-anim {
  animation: section-fade-in 0.22s cubic-bezier(0.16, 1, 0.3, 1) both;
}

.policy-tab-btn {
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}
.policy-tab-btn:hover:not(.active) {
  background-color: ${T.surface2 || 'rgba(255, 255, 255, 0.06)'} !important;
  color: ${T.text} !important;
  transform: translateY(-1px);
}
.policy-tab-btn.active {
  box-shadow: 0 4px 14px ${T.accent || T.primary}35;
}
`;

const SECTIONS = [
  { id: 'settings', label: 'تنظیمات عددی', icon: Hash },
  { id: 'caps', label: 'سقف تخفیف', icon: Percent },
  { id: 'windows', label: 'بازه‌های زمانی', icon: Clock },
  { id: 'regions', label: 'مناطق', icon: MapPin },
];

export default function PolicyPanel() {
  const [section, setSection] = useState('settings');

  return (
    <>
      <style>{CSS}</style>
      <div style={{ display: 'grid', gap: 20 }}>

        {/* هدر بخش مدیریت سیاست‌ها */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: 16,
          background: T.surface,
          padding: '18px 22px',
          borderRadius: 16,
          border: `1px solid ${T.border}`,
          boxShadow: '0 4px 20px rgba(0,0,0,0.02)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <div style={{
              width: 42,
              height: 42,
              borderRadius: 12,
              background: `linear-gradient(135deg, ${T.accent || T.primary}25, ${T.accent || T.primary}08)`,
              color: T.accent || T.primary,
              display: 'grid',
              placeItems: 'center',
              border: `1px solid ${T.accent || T.primary}30`
            }}>
              <Sliders size={20} />
            </div>
            <div>
              <h1 style={{ fontSize: 16.5, fontWeight: 700, margin: 0, color: T.text, fontFamily: FONT }}>
                سیاست‌ها و قوانین محاسباتی
              </h1>
              <span style={{ fontSize: 12, color: T.textSecondary, marginTop: 3, display: 'block' }}>
                تنظیم پارامترهای تخفیف، محدودیت‌های زمانی و قلمرو جغرافیایی
              </span>
            </div>
          </div>

          {/* تب‌های انتخاب بخش */}
          <div style={{
            display: 'flex',
            gap: 6,
            flexWrap: 'wrap',
            background: T.bg,
            padding: 5,
            borderRadius: 12,
            border: `1px solid ${T.border}`
          }}>
            {SECTIONS.map((s) => {
              const Icon = s.icon;
              const isActive = section === s.id;
              return (
                <button
                  key={s.id}
                  onClick={() => setSection(s.id)}
                  className={`policy-tab-btn ${isActive ? 'active' : ''}`}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 8,
                    padding: '8px 16px',
                    borderRadius: 9,
                    fontSize: 12.5,
                    fontWeight: isActive ? 700 : 500,
                    fontFamily: FONT,
                    border: 'none',
                    background: isActive ? (T.accent || T.primary) : 'transparent',
                    color: isActive ? '#06202a' : T.textSecondary,
                    cursor: 'pointer',
                  }}
                >
                  <Icon size={15} strokeWidth={isActive ? 2.5 : 2} />
                  {s.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* کانتینر نمایش محتوای تب فعال با انیمیشن */}
        <div key={section} className="tab-content-anim">
          {section === 'settings' && <PolicySettingsSection />}
          {section === 'caps' && <DiscountCapsSection />}
          {section === 'windows' && <TimeWindowsSection />}
          {section === 'regions' && <RegionsSection />}
        </div>

      </div>
    </>
  );
}