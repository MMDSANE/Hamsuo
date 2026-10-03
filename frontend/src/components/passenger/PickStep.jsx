import { useState } from 'react';
import MapShell from '../common/MapShell';
import FixedCenterMapPicker from '../map/FixedCenterMapPicker';
import AddressSearch from '../map/AddressSearch';
import { Progress, Alert, Spinner } from '../common/Blocks';
import { T, btn } from '../common/ui';

export default function PickStep({ kind, initialCenter, onConfirm, onBack, busy = false, error = '', menu }) {
  const [current, setCurrent] = useState(null);
  const [target, setTarget] = useState(null);
  const isOrigin = kind === 'origin';

  return (
    <MapShell
      menu={menu}
      top={<AddressSearch onSelect={(r) => setTarget({ latitude: r.latitude, longitude: r.longitude })} />}
      map={
        <FixedCenterMapPicker
          initialCenter={initialCenter}
          origin={isOrigin ? null : initialCenter} // نمایش پین مبدأ هنگام انتخاب مقصد
          target={target}
          onChange={setCurrent}
          height="100%"
          label={isOrigin ? 'مبدأ' : 'مقصد'}
          color={isOrigin ? T.accent : T.primary}
        />
      }
    >
      <Progress step={isOrigin ? 1 : 2} />

      <div style={{ display: 'grid', gap: 2 }}>
        <b style={{ fontSize: 17, color: T.text }}>
          {isOrigin ? 'مبدأ را روی نقشه انتخاب کن' : 'مقصد را روی نقشه انتخاب کن'}
        </b>
        <span style={{ fontSize: 13, color: T.textSecondary }}>
          نقشه را حرکت بده تا سنجاق روی نقطه‌ی دقیق قرار بگیرد
        </span>
      </div>

      {error && <Alert>{error}</Alert>}

      <div style={{ display: 'grid', gap: 10, gridTemplateColumns: isOrigin ? '1fr' : '2fr 1fr' }}>
        <button
          onClick={() => onConfirm(current)}
          disabled={!current || busy}
          style={btn(T.primary, '#fff', !current || busy)}
        >
          {busy ? (
            <>
              <Spinner />
              در حال پردازش...
            </>
          ) : isOrigin ? (
            'تأیید مبدأ'
          ) : (
            'تأیید مقصد'
          )}
        </button>

        {onBack && (
          <button onClick={onBack} disabled={busy} style={btn(T.surface2, T.text, busy)}>
            بازگشت
          </button>
        )}
      </div>
    </MapShell>
  );
}