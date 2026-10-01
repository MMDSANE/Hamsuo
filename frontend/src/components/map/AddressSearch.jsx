import { useEffect, useState } from 'react';
import { searchAddress } from '../../services/map/geo.js';

const T = {
  bg: '#0B0F14',
  surface: '#151B23',
  surface2: '#1C2530',
  border: '#293442',
  primary: '#2563EB',
  primaryHover: '#3B82F6',
  accent: '#06B6D4',
  textPrimary: '#F8FAFC',
  textSecondary: '#94A3B8',
  textMuted: '#64748B',
  danger: '#EF4444',
};

export default function AddressSearch({ onSelect, placeholder = 'جستجوی آدرس...' }) {
  const [q, setQ] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [empty, setEmpty] = useState(false);
  const [error, setError] = useState('');
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    setEmpty(false);
    setError('');
    if (q.trim().length < 3) {
      setResults([]);
      setIsOpen(false);
      return;
    }
    const ctrl = new AbortController();
    const t = setTimeout(async () => {
      setLoading(true);
      setIsOpen(true);
      try {
        const r = await searchAddress(q.trim(), ctrl.signal);
        setResults(r);
        setEmpty(r.length === 0);
      } catch (e) {
        if (e.name !== 'AbortError') setError('جستجو ناموفق بود.');
      } finally {
        setLoading(false);
      }
    }, 600);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [q]);

  const pick = (r) => {
    onSelect(r);
    setQ('');
    setResults([]);
    setIsOpen(false);
  };

  const clearInput = () => {
    setQ('');
    setResults([]);
    setIsOpen(false);
  };

  return (
    <div dir="rtl" style={{ position: 'relative' }}>
      <style>{`
        @keyframes search-fade-in {
          from { opacity: 0; transform: translateY(-8px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes search-spinner {
          to { transform: rotate(360deg); }
        }
        .search-input {
          width: 100%;
          box-sizing: border-box;
          padding: 12px 44px 12px 40px;
          background: ${T.surface};
          border: 1.5px solid ${T.border};
          border-radius: 12px;
          color: ${T.textPrimary};
          font-size: 14px;
          font-family: 'Vazirmatn', system-ui, sans-serif;
          outline: none;
          transition: all 0.2s;
        }
        .search-input::placeholder {
          color: ${T.textMuted};
        }
        .search-input:focus {
          border-color: ${T.primary};
          background: ${T.surface2};
          box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.15);
        }
        .search-item {
          padding: 12px 14px;
          cursor: pointer;
          border-top: 1px solid ${T.border};
          font-size: 13px;
          color: ${T.textPrimary};
          transition: background 0.15s;
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .search-item:hover {
          background: ${T.surface2};
        }
        .search-item:first-child {
          border-top: none;
        }
        .search-icon-btn {
          position: absolute;
          background: none;
          border: none;
          cursor: pointer;
          padding: 0;
          display: grid;
          place-items: center;
          transition: opacity 0.2s;
        }
        .search-icon-btn:hover {
          opacity: 0.7;
        }
      `}</style>

      {/* Input Container */}
      <div style={{ position: 'relative' }}>
        {/* Search Icon (Right side - RTL) */}
        <div
          className="search-icon-btn"
          style={{
            right: 14,
            top: '50%',
            transform: 'translateY(-50%)',
            width: 20,
            height: 20,
          }}
        >
          {loading ? (
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke={T.primary}
              strokeWidth="2.5"
              strokeLinecap="round"
              style={{ animation: 'search-spinner 0.8s linear infinite' }}
            >
              <path d="M21 12a9 9 0 1 1-6.219-8.56" />
            </svg>
          ) : (
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke={T.textMuted}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          )}
        </div>

        <input
          className="search-input"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={placeholder}
          autoComplete="off"
        />

        {/* Clear Button (Left side) */}
        {q && (
          <button
            className="search-icon-btn"
            onClick={clearInput}
            style={{
              left: 14,
              top: '50%',
              transform: 'translateY(-50%)',
              width: 20,
              height: 20,
            }}
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke={T.textMuted}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        )}
      </div>

      {/* Dropdown */}
      {isOpen && (results.length > 0 || loading || empty || error) && (
        <ul
          style={{
            position: 'absolute',
            top: 'calc(100% + 8px)',
            left: 0,
            right: 0,
            zIndex: 2000,
            margin: 0,
            padding: 0,
            listStyle: 'none',
            background: T.surface,
            border: `1px solid ${T.border}`,
            borderRadius: 12,
            overflow: 'hidden',
            boxShadow: '0 16px 48px rgba(0,0,0,0.4)',
            animation: 'search-fade-in 0.2s ease',
            maxHeight: 280,
            overflowY: 'auto',
          }}
        >
          {/* Loading State */}
          {loading && (
            <li
              style={{
                padding: 16,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: 10,
                color: T.textSecondary,
                fontSize: 13,
              }}
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke={T.primary}
                strokeWidth="2"
                strokeLinecap="round"
                style={{ animation: 'search-spinner 0.8s linear infinite' }}
              >
                <path d="M21 12a9 9 0 1 1-6.219-8.56" />
              </svg>
              در حال جستجو...
            </li>
          )}

          {/* Error State */}
          {error && !loading && (
            <li
              style={{
                padding: 16,
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                color: T.danger,
                fontSize: 13,
              }}
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
              {error}
            </li>
          )}

          {/* Empty State */}
          {empty && !loading && !error && (
            <li
              style={{
                padding: 16,
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                color: T.textMuted,
                fontSize: 13,
              }}
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="11" cy="11" r="8" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
                <line x1="8" y1="11" x2="14" y2="11" />
              </svg>
              نتیجه‌ای پیدا نشد
            </li>
          )}

          {/* Results */}
          {results.map((r, i) => (
            <li
              key={i}
              className="search-item"
              onClick={() => pick(r)}
            >
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke={T.accent}
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{ flexShrink: 0 }}
              >
                <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z" />
                <circle cx="12" cy="10" r="3" />
              </svg>
              <span style={{ lineHeight: 1.5 }}>{r.label}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}