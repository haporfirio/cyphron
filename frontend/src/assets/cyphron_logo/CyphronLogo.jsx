import React from 'react';

/**
 * Cyphron Logo - Geometric Rhino
 * 
 * @param {object} props
 * @param {'vertical'|'horizontal'|'icon'} props.variant - Logo variant
 * @param {number} props.width - Width in pixels (height auto-scales)
 * @param {string} props.className - Additional CSS class
 */
export default function CyphronLogo({ variant = 'horizontal', width = 200, className = '' }) {
  if (variant === 'icon') {
    return (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 512 512"
        fill="none"
        width={width}
        height={width}
        className={className}
      >
        <rect width="512" height="512" rx="102" fill="#0D1630" />
        <g transform="translate(256,270)">
          <path d="M-100,-35 L-78,-105 L0,-125 L78,-105 L100,-35 L85,55 L50,100 L-50,100 L-85,55 Z" fill="#111E3A" />
          <path d="M-78,-105 L0,-125 L78,-105 L65,-60 L0,-70 L-65,-60 Z" fill="#0A1024" />
          <path d="M-18,-125 L0,-195 L18,-125 Z" fill="#0066FF" />
          <path d="M0,-195 L18,-125 L9,-125 L0,-180 Z" fill="#3388FF" fillOpacity="0.55" />
          <path d="M-10,-80 L0,-100 L10,-80 Z" fill="#0066FF" fillOpacity="0.65" />
          <path d="M-65,-60 L-100,-35 L-90,20 L-70,10 Z" fill="#0D1630" />
          <path d="M65,-60 L100,-35 L90,20 L70,10 Z" fill="#0D1630" />
          <path d="M-78,-105 L-105,-130 L-85,-95 Z" fill="#0D1630" />
          <path d="M78,-105 L105,-130 L85,-95 Z" fill="#0D1630" />
          <circle cx="-45" cy="-25" r="14" fill="#0066FF" fillOpacity="0.25" />
          <circle cx="45" cy="-25" r="14" fill="#0066FF" fillOpacity="0.25" />
          <circle cx="-45" cy="-25" r="9" fill="#0066FF" />
          <circle cx="45" cy="-25" r="9" fill="#0066FF" />
          <circle cx="-45" cy="-25" r="4" fill="#99CCFF" />
          <circle cx="45" cy="-25" r="4" fill="#99CCFF" />
          <circle cx="-18" cy="40" r="8" fill="#0A1024" />
          <circle cx="18" cy="40" r="8" fill="#0A1024" />
          <path d="M-50,100 L0,115 L50,100 L35,80 L0,85 L-35,80 Z" fill="#0D1630" />
          <line x1="-90" y1="20" x2="-115" y2="30" stroke="#0066FF" strokeWidth="1.2" strokeOpacity="0.35" />
          <line x1="-115" y1="30" x2="-115" y2="65" stroke="#0066FF" strokeWidth="1.2" strokeOpacity="0.35" />
          <circle cx="-115" cy="65" r="3" fill="#0066FF" fillOpacity="0.35" />
          <line x1="90" y1="20" x2="115" y2="30" stroke="#0066FF" strokeWidth="1.2" strokeOpacity="0.35" />
          <line x1="115" y1="30" x2="115" y2="65" stroke="#0066FF" strokeWidth="1.2" strokeOpacity="0.35" />
          <circle cx="115" cy="65" r="3" fill="#0066FF" fillOpacity="0.35" />
        </g>
      </svg>
    );
  }

  if (variant === 'vertical') {
    return (
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 400 460"
        fill="none"
        width={width}
        className={className}
      >
        <g transform="translate(200,185)">
          <path d="M0,-135 L90,-90 L110,-10 L100,70 L55,120 L0,140 L-55,120 L-100,70 L-110,-10 L-90,-90 Z" fill="#0066FF" fillOpacity="0.04" stroke="#0066FF" strokeWidth="0.3" strokeOpacity="0.15" />
          <path d="M-58,-90 L0,-100 L58,-90 L63,-52 L42,-32 L0,-37 L-42,-32 L-63,-52 Z" fill="#0A1024" />
          <path d="M-63,-52 L-42,-32 L-52,12 L-73,6 L-78,-22 Z" fill="#0D1630" />
          <path d="M63,-52 L42,-32 L52,12 L73,6 L78,-22 Z" fill="#0D1630" />
          <path d="M-42,-32 L0,-37 L42,-32 L52,12 L36,42 L0,52 L-36,42 L-52,12 Z" fill="#111E3A" />
          <path d="M-12,-37 L0,-42 L12,-37 L8,0 L0,5 L-8,0 Z" fill="#0A1024" fillOpacity="0.5" />
          <path d="M-36,42 L0,52 L36,42 L26,68 L0,75 L-26,68 Z" fill="#0D1630" />
          <path d="M-58,-90 L-75,-108 L-63,-82 Z" fill="#0D1630" />
          <path d="M58,-90 L75,-108 L63,-82 Z" fill="#0D1630" />
          <path d="M-9,-100 L0,-148 L9,-100 Z" fill="#0066FF" />
          <path d="M0,-148 L9,-100 L4,-100 L0,-138 Z" fill="#3388FF" fillOpacity="0.6" />
          <path d="M-5,-72 L0,-85 L5,-72 Z" fill="#0066FF" fillOpacity="0.7" />
          <circle cx="-12" cy="26" r="4" fill="#0A1024" />
          <circle cx="12" cy="26" r="4" fill="#0A1024" />
          <circle cx="-30" cy="-16" r="6" fill="#0066FF" fillOpacity="0.3" />
          <circle cx="30" cy="-16" r="6" fill="#0066FF" fillOpacity="0.3" />
          <circle cx="-30" cy="-16" r="4" fill="#0066FF" />
          <circle cx="30" cy="-16" r="4" fill="#0066FF" />
          <circle cx="-30" cy="-16" r="1.8" fill="#99CCFF" />
          <circle cx="30" cy="-16" r="1.8" fill="#99CCFF" />
          <line x1="-73" y1="6" x2="-95" y2="16" stroke="#0066FF" strokeWidth="0.7" strokeOpacity="0.4" />
          <line x1="-95" y1="16" x2="-95" y2="48" stroke="#0066FF" strokeWidth="0.7" strokeOpacity="0.4" />
          <circle cx="-95" cy="48" r="2" fill="#0066FF" fillOpacity="0.4" />
          <line x1="73" y1="6" x2="95" y2="16" stroke="#0066FF" strokeWidth="0.7" strokeOpacity="0.4" />
          <line x1="95" y1="16" x2="95" y2="48" stroke="#0066FF" strokeWidth="0.7" strokeOpacity="0.4" />
          <circle cx="95" cy="48" r="2" fill="#0066FF" fillOpacity="0.4" />
        </g>
        <text x="200" y="375" textAnchor="middle" fontFamily="'Inter','Helvetica Neue',Arial,sans-serif" fontSize="38" fontWeight="500" letterSpacing="10" fill="#FFFFFF">CYPHRON</text>
        <text x="200" y="400" textAnchor="middle" fontFamily="'Inter','Helvetica Neue',Arial,sans-serif" fontSize="11" fontWeight="400" letterSpacing="5" fill="#0066FF" fillOpacity="0.8">AIOPS CYBERSECURITY</text>
        <line x1="115" y1="416" x2="285" y2="416" stroke="#0066FF" strokeWidth="0.5" strokeOpacity="0.25" />
      </svg>
    );
  }

  // Default: horizontal
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 520 80"
      fill="none"
      width={width}
      className={className}
    >
      <circle cx="40" cy="40" r="34" fill="#0D1630" />
      <circle cx="40" cy="40" r="34" fill="none" stroke="#0066FF" strokeWidth="0.4" strokeOpacity="0.25" />
      <g transform="translate(40,42)">
        <path d="M-17,-6 L-13,-18 L0,-21 L13,-18 L17,-6 L14,9 L8.5,17 L-8.5,17 L-14,9 Z" fill="#111E3A" />
        <path d="M-3,-21 L0,-32 L3,-21 Z" fill="#0066FF" />
        <path d="M0,-32 L3,-21 L1.5,-21 L0,-29 Z" fill="#3388FF" fillOpacity="0.5" />
        <circle cx="-7" cy="-6" r="2.6" fill="#0066FF" />
        <circle cx="7" cy="-6" r="2.6" fill="#0066FF" />
        <circle cx="-7" cy="-6" r="1" fill="#99CCFF" />
        <circle cx="7" cy="-6" r="1" fill="#99CCFF" />
        <circle cx="-4" cy="7" r="1.8" fill="#0A1024" />
        <circle cx="4" cy="7" r="1.8" fill="#0A1024" />
        <path d="M-13,-18 L-19,-24 L-15,-16 Z" fill="#0D1630" />
        <path d="M13,-18 L19,-24 L15,-16 Z" fill="#0D1630" />
        <line x1="-17" y1="-6" x2="-22" y2="-6" stroke="#0066FF" strokeWidth="0.4" strokeOpacity="0.3" />
        <circle cx="-22" cy="-6" r="1" fill="#0066FF" fillOpacity="0.3" />
        <line x1="17" y1="-6" x2="22" y2="-6" stroke="#0066FF" strokeWidth="0.4" strokeOpacity="0.3" />
        <circle cx="22" cy="-6" r="1" fill="#0066FF" fillOpacity="0.3" />
      </g>
      <text x="92" y="36" fontFamily="'Inter','Helvetica Neue',Arial,sans-serif" fontSize="28" fontWeight="500" letterSpacing="8" fill="#FFFFFF">CYPHRON</text>
      <text x="92" y="56" fontFamily="'Inter','Helvetica Neue',Arial,sans-serif" fontSize="9" fontWeight="400" letterSpacing="4" fill="#0066FF" fillOpacity="0.7">AIOPS CYBERSECURITY</text>
    </svg>
  );
}
