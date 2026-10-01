import { useEffect, useState } from 'react';
import logo from '../assets/logo.png';

const T = {
  bg: '#0B0F14',
  primary: '#2563EB',
  accent: '#06B6D4',
};

export default function SplashScreen() {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          clearInterval(timer);
          return 100;
        }
        return prev + 2;
      });
    }, 30);

    return () => clearInterval(timer);
  }, []);

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: T.bg,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 9999,
      }}
    >
      <style>{`
        @keyframes splash-float {
          0%, 100% { transform: translateY(0px) scale(1); }
          50% { transform: translateY(-20px) scale(1.05); }
        }
        @keyframes splash-pulse {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.6; transform: scale(0.95); }
        }
        @keyframes splash-glow {
          0%, 100% { box-shadow: 0 0 60px rgba(37, 99, 235, 0.3); }
          50% { box-shadow: 0 0 100px rgba(6, 182, 212, 0.5); }
        }
      `}</style>

      {/* Logo Container */}
      <div
        style={{
          animation: 'splash-float 3s ease-in-out infinite, splash-glow 3s ease-in-out infinite',
          marginBottom: 40,
        }}
      >
        <img
          src={logo}
          alt="همسو"
          style={{
            width: 140,
            height: 140,
            objectFit: 'contain',
            filter: 'drop-shadow(0 20px 40px rgba(37, 99, 235, 0.4))',
          }}
        />
      </div>

      {/* Brand Name */}
      <h1
        style={{
          fontSize: 32,
          fontWeight: 800,
          margin: '0 0 8px 0',
          background: `linear-gradient(135deg, ${T.primary} 20%, ${T.accent} 80%)`,
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          backgroundClip: 'text',
          letterSpacing: '-0.02em',
          animation: 'splash-pulse 2s ease-in-out infinite',
        }}
      >
        HAMSUO
      </h1>

      {/* Tagline */}
      <p
        style={{
          fontSize: 14,
          color: '#94A3B8',
          margin: '0 0 48px 0',
          fontWeight: 500,
        }}
      >
        پلتفرم هوشمند مچینگ حمل‌ونقل
      </p>

      {/* Loading Bar */}
      <div
        style={{
          width: 200,
          height: 4,
          background: '#1C2530',
          borderRadius: 2,
          overflow: 'hidden',
          position: 'relative',
        }}
      >
        <div
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            height: '100%',
            width: `${progress}%`,
            background: `linear-gradient(90deg, ${T.primary}, ${T.accent})`,
            borderRadius: 2,
            transition: 'width 0.1s ease-out',
            boxShadow: `0 0 20px ${T.primary}80`,
          }}
        />
      </div>

      {/* Loading Dots */}
      <div
        style={{
          display: 'flex',
          gap: 8,
          marginTop: 16,
        }}
      >
        {[0, 1, 2].map((i) => (
          <div
            key={i}
            style={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              background: T.primary,
              animation: `splash-pulse 1.5s ease-in-out ${i * 0.2}s infinite`,
            }}
          />
        ))}
      </div>
    </div>
  );
}