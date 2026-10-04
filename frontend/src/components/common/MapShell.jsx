import { T, FONT, glass, sheet, grabber } from './ui';
import { useRealtimeStatus } from '../../hooks/useRealtime';

const COLOR = {
  open: T.success,
  connecting: T.warning,
  closed: T.danger,
  idle: T.textMuted,
};

const LABEL = {
  open: 'اتصال زنده',
  connecting: 'در حال اتصال',
  closed: 'اتصال قطع است',
  idle: 'اتصال قطع است',
};

const SHELL_CSS = `
.hm-root{
  min-height:100vh;
  min-height:100dvh;
  background:${T.bg};
  color:${T.text};
  font-family:${FONT}
}

.hm-shell{
  position:relative;
  height:100vh;
  height:100dvh;
  max-width:480px;
  margin:0 auto;
  overflow:hidden;
  background:${T.bg}
}

@media (min-width:520px){
  .hm-shell{
    border-inline:1px solid ${T.border}
  }
}

.hm-topbar{
  position:absolute;
  z-index:40;
  top:0;
  left:0;
  right:0;
  pointer-events:none;
  padding:calc(8px + env(safe-area-inset-top, 0px)) 12px 0;
  display:flex;
  align-items:center;
  justify-content:space-between
}

.hm-topbar > *{
  pointer-events:auto
}

.hm-flow{
  position:relative;
  display:flex;
  flex-direction:column;
  height:100%
}

.hm-map{
  position:relative;
  flex:1;
  min-height:0;
  background:${T.bg}
}

.hm-map-fill{
  position:absolute;
  inset:0
}

.hm-map-fill > div{
  border-radius:0!important;
  border:0!important;
  box-shadow:none!important
}

.hm-map-fill > div > div[dir="rtl"]{
  bottom:28px!important
}

.hm-search{
  position:absolute;
  z-index:20;
  left:12px;
  right:12px;
  top:calc(60px + env(safe-area-inset-top, 0px))
}

.hm-search input{
  width:100%;
  box-sizing:border-box;
  height:48px;
  padding:0 14px;
  border-radius:12px;
  background:rgba(21,27,35,.96)!important;
  border:1px solid ${T.border}!important;
  color:${T.text}!important;
  font:inherit;
  font-size:14px
}

@media (min-width:900px){
  .hm-shell{
    max-width:none;
    border:0
  }

  .hm-topbar{
    padding-inline:20px
  }

  .hm-map{
    position:absolute;
    inset:0;
    flex:none
  }

  .hm-sheet{
    position:absolute!important;
    top:auto!important;
    bottom:20px!important;
    right:20px!important;
    width:400px;
    box-sizing:border-box;
    margin:0!important;
    max-height:calc(100% - 100px)!important;
    border:1px solid ${T.border}!important;
    border-radius:20px!important;
    box-shadow:0 12px 40px rgba(0,0,0,.45)!important
  }

  .hm-grabber{
    display:none
  }

  .hm-map-fill > div > div[dir="rtl"]{
    right:440px!important;
    left:20px!important;
    bottom:20px!important
  }

  .hm-search{
    left:20px;
    right:auto;
    width:380px;
    top:68px
  }
}

.hm-root input,
.hm-root select{
  outline:none
}

.hm-root input::placeholder{
  color:${T.textMuted}
}

.hm-root input:not([type=range]):focus{
  border-color:${T.accent}!important;
  box-shadow:0 0 0 3px rgba(6,182,212,.18)
}

.hm-root button:not(:disabled):active{
  transform:scale(.98)
}
`;

function LiveDot() {
  const status = useRealtimeStatus();

  return (
    <div
      title={LABEL[status]}
      style={{
        position: 'absolute',
        top: 62,
        right: 23,
        zIndex: 45,
        width: 22,
        height: 22,
        borderRadius: '50%',
        background: 'rgba(21, 27, 35, 0.92)',
        border: `1px solid ${T.border}`,
        display: 'grid',
        placeItems: 'center',
      }}
    >
      <span
        style={{
          width: 9,
          height: 9,
          borderRadius: '50%',
          background: COLOR[status],
        }}
      />
    </div>
  );
}

export default function MapShell({
  map,
  top,
  menu,
  children,
  title = 'پنل مسافر',
}) {
  return (
    <div dir="rtl" className="hm-root">
      <style>{SHELL_CSS}</style>

      <div className="hm-shell">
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
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                background: T.accent,
              }}
            />
            {title}
          </div>

          {menu}
        </div>

        <LiveDot />

        <div className="hm-flow">
          <div className="hm-map">
            <div className="hm-map-fill">
              {map}
            </div>

            {top && (
              <div className="hm-search">
                {top}
              </div>
            )}
          </div>

          <div className="hm-sheet" style={sheet}>
            <div className="hm-grabber" style={grabber} />
            {children}
          </div>
        </div>
      </div>
    </div>
  );
}
