import rhinoImg from './rhino_logo_transparent.png';

interface CyphronLogoProps {
  variant?: 'vertical' | 'horizontal' | 'icon';
  width?: number;
  className?: string;
}

export default function CyphronLogo({ variant = 'horizontal', width = 200, className = '' }: CyphronLogoProps) {
  if (variant === 'icon') {
    return (
      <img
        src={rhinoImg}
        alt="Cyphron"
        width={width}
        height={width}
        style={{ display: 'block' }}
      />
    );
  }

  if (variant === 'vertical') {
    const imgSize = Math.round(width * 0.72);
    return (
      <div className={className} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px', width }}>
        <img
          src={rhinoImg}
          alt="Cyphron"
          width={imgSize}
          height={imgSize}
          style={{ display: 'block' }}
        />
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '5px' }}>
          <span style={{ fontFamily: "'Inter','Helvetica Neue',Arial,sans-serif", fontSize: '34px', fontWeight: 500, letterSpacing: '9px', color: '#FFFFFF', lineHeight: 1 }}>
            CYPHRON
          </span>
          <span style={{ fontFamily: "'Inter','Helvetica Neue',Arial,sans-serif", fontSize: '10px', fontWeight: 400, letterSpacing: '4px', color: '#4d70ff', opacity: 0.8 }}>
            AIOPS CYBERSECURITY
          </span>
        </div>
      </div>
    );
  }

  // Default: horizontal (navbar)
  return (
    <div className={className} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
      <img
        src={rhinoImg}
        alt="Cyphron"
        width={38}
        height={38}
        style={{ display: 'block', flexShrink: 0 }}
      />
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1px' }}>
        <span style={{ fontFamily: "'Inter','Helvetica Neue',Arial,sans-serif", fontSize: '16px', fontWeight: 500, letterSpacing: '5px', color: '#FFFFFF', lineHeight: 1 }}>
          CYPHRON
        </span>
        <span style={{ fontFamily: "'Inter','Helvetica Neue',Arial,sans-serif", fontSize: '7px', fontWeight: 400, letterSpacing: '2.5px', color: '#4d70ff', opacity: 0.75 }}>
          AIOPS CYBERSECURITY
        </span>
      </div>
    </div>
  );
}
