import React from "react";

export const ChipStackIcon: React.FC<{ size?: number; color?: string }> = ({ size = 30, color = "#F5D582" }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" style={{ flexShrink: 0 }}>
    <polygon points="16,4 28,10 16,16 4,10" fill={color} opacity="0.95" />
    <polygon points="4,15 16,21 28,15 28,18 16,24 4,18" fill={color} opacity="0.65" />
    <polygon points="4,20 16,26 28,20 28,23 16,29 4,23" fill={color} opacity="0.4" />
  </svg>
);

export const WaferDieIcon: React.FC<{ size?: number; color?: string }> = ({ size = 30, color = "#F5D582" }) => (
  <svg width={size} height={size} viewBox="0 0 32 32" style={{ flexShrink: 0 }}>
    <rect x="7" y="7" width="18" height="18" rx="3" fill="none" stroke={color} strokeWidth="2.2" />
    <rect x="11" y="11" width="10" height="10" rx="1.5" fill={color} opacity="0.85" />
    {[11, 16, 21].map((p) => (
      <g key={p} stroke={color} strokeWidth="1.8">
        <line x1={p} y1="2" x2={p} y2="7" />
        <line x1={p} y1="25" x2={p} y2="30" />
        <line x1="2" y1={p} x2="7" y2={p} />
        <line x1="25" y1={p} x2="30" y2={p} />
      </g>
    ))}
  </svg>
);
