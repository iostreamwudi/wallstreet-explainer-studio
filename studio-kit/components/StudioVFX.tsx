import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { FONTS } from "../theme";

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));

export const settle = (frame: number, startFrame: number, dur = 12): number => {
  const t = clamp01((frame - startFrame) / Math.max(1, dur));
  return 1 - Math.pow(1 - t, 3.3);
};

export const quintic = (frame: number, startFrame: number, dur = 24): number => {
  const t = clamp01((frame - startFrame) / Math.max(1, dur));
  return t * t * t * (t * (t * 6 - 15) + 10);
};

// ============================================================================
// 1. 35mm DYNAMIC FILM GRAIN + FLOATING WARM DUST MOTES + TUNGSTEN BREATHING
// ============================================================================
const DUST_SPECS = [
  { x: 140, y: 280, r: 2.2, vx: 0.35, vy: -0.45, ph: 0.2 },
  { x: 420, y: 540, r: 3.0, vx: -0.22, vy: -0.38, ph: 1.1 },
  { x: 860, y: 410, r: 2.0, vx: 0.28, vy: -0.52, ph: 2.4 },
  { x: 260, y: 920, r: 2.6, vx: 0.18, vy: -0.32, ph: 3.2 },
  { x: 740, y: 810, r: 3.4, vx: -0.30, vy: -0.42, ph: 4.0 },
  { x: 520, y: 1180, r: 2.1, vx: 0.26, vy: -0.48, ph: 5.1 },
  { x: 920, y: 1050, r: 2.8, vx: -0.24, vy: -0.36, ph: 1.9 },
  { x: 180, y: 1360, r: 2.5, vx: 0.32, vy: -0.40, ph: 2.9 },
  { x: 640, y: 310, r: 1.8, vx: -0.18, vy: -0.30, ph: 0.7 },
  { x: 350, y: 1490, r: 2.4, vx: 0.22, vy: -0.44, ph: 3.8 },
];

export const CinemaFilmAtmosphere: React.FC = () => {
  const frame = useCurrentFrame();
  const grainShiftX = ((frame * 37) % 120) - 60;
  const grainShiftY = ((frame * 53) % 120) - 60;
  const lampBreath = 0.08 + Math.sin(frame * 0.045) * 0.025;

  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 55, overflow: "hidden" }}>
      {/* Warm overhead tungsten breathing pool + subtle documentary edge vignette */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 72% 48% at 50% 30%, rgba(255, 226, 175, ${lampBreath.toFixed(3)}) 0%, transparent 66%), radial-gradient(ellipse 92% 76% at 50% 44%, transparent 56%, rgba(5,5,7,0.72) 100%), linear-gradient(180deg, rgba(6,6,8,0.28) 0%, transparent 12%, transparent 72%, rgba(6,6,8,0.88) 90%, rgba(6,6,8,0.97) 100%)`,
        }}
      />

      {/* Floating warm dust motes drifting lazily through the desk spotlight */}
      <svg width="1080" height="1920" viewBox="0 0 1080 1920" style={{ position: "absolute", inset: 0 }}>
        {DUST_SPECS.map((d, i) => {
          const cx = ((d.x + frame * d.vx + 1080) % 1080);
          const cy = ((d.y + frame * d.vy + 1920) % 1920);
          const op = 0.14 + Math.abs(Math.sin(frame * 0.03 + d.ph)) * 0.26;
          return (
            <circle key={i} cx={cx} cy={cy} r={d.r} fill="#FFE9BF" opacity={op} />
          );
        })}
      </svg>

      {/* Ultra-subtle dynamic 35mm organic film grain texture */}
      <svg
        width="1240"
        height="2080"
        style={{
          position: "absolute",
          left: grainShiftX - 80,
          top: grainShiftY - 80,
          opacity: 0.045,
          mixBlendMode: "overlay",
        }}
      >
        <filter id="studio35mmGrain">
          <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#studio35mmGrain)" />
      </svg>
    </AbsoluteFill>
  );
};

// ============================================================================
// 2. FEATHERED PHYSICAL DESK PROP (ZERO RECTANGULAR STICKER EDGES!)
// ============================================================================
export const FeatheredDeskProp: React.FC<{
  src: string;
  width: number;
  height: number;
  featherPct?: number;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({ src, width, height, featherPct = 14, style, children }) => {
  const maskH = `linear-gradient(90deg, transparent 0%, black ${featherPct}%, black ${100 - featherPct}%, transparent 100%)`;
  const maskV = `linear-gradient(180deg, transparent 0%, black ${featherPct}%, black ${100 - featherPct}%, transparent 100%)`;
  return (
    <div style={{ position: "relative", width, height, ...style }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          WebkitMaskImage: `${maskH}, ${maskV}`,
          WebkitMaskComposite: "source-in",
          maskImage: `${maskH}, ${maskV}`,
          maskComposite: "intersect",
        }}
      >
        <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
      </div>
      {children}
    </div>
  );
};

// ============================================================================
// 3. CROSSED RED SECURITY SEAL TAPE (SLAPS X-SHAPED & TEARS APART!)
// ============================================================================
export const CrossedSealTape: React.FC<{
  slapFrame1: number;
  slapFrame2: number;
  ripFrame?: number;
  label?: string;
}> = ({ slapFrame1, slapFrame2, ripFrame = 99999, label = "SEALED · 已封存" }) => {
  const frame = useCurrentFrame();
  const s1 = settle(frame, slapFrame1, 9);
  const s2 = settle(frame, slapFrame2, 9);
  const rip = quintic(frame, ripFrame, 12);

  const stripStyle = (angle: number, prog: number, dir: number): React.CSSProperties => ({
    position: "absolute",
    left: -80,
    right: -80,
    top: "46%",
    height: 54,
    background: "repeating-linear-gradient(-45deg, #C9281D, #C9281D 24px, #A51D14 24px, #A51D14 48px)",
    boxShadow: "0 14px 32px rgba(0,0,0,0.75)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontFamily: FONTS.mono,
    fontSize: 22,
    fontWeight: 900,
    color: "#FFF4E6",
    letterSpacing: 3,
    transform: `rotate(${angle}deg) scaleX(${prog}) translateX(${rip * dir * 380}px)`,
    opacity: prog * (1 - rip),
  });

  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 18 }}>
      {s1 > 0.01 && <div style={stripStyle(-16, s1, -1)}>{label}</div>}
      {s2 > 0.01 && <div style={stripStyle(16, s2, 1)}>{label}</div>}
    </div>
  );
};

// ============================================================================
// 4. SVG HAND-DRAWN RED BALLPOINT PEN CIRCLE (ORGANIC EDITORIAL ANNOTATION!)
// ============================================================================
export const HandDrawnRedCircle: React.FC<{
  startFrame: number;
  width: number;
  height: number;
  style?: React.CSSProperties;
}> = ({ startFrame, width, height, style }) => {
  const frame = useCurrentFrame();
  const prog = quintic(frame, startFrame, 20);
  if (prog <= 0.01) return null;

  return (
    <svg
      width={width}
      height={height}
      viewBox="0 0 360 110"
      style={{ position: "absolute", pointerEvents: "none", overflow: "visible", ...style }}
    >
      <path
        d="M 45 24 C 130 4, 285 6, 336 38 C 362 56, 342 96, 232 102 C 122 108, 16 94, 10 56 C 5 26, 78 14, 148 16"
        fill="none"
        stroke="#C9241B"
        strokeWidth="6.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={980}
        strokeDashoffset={980 * (1 - prog)}
        style={{ filter: "drop-shadow(0 2px 4px rgba(180,20,10,0.35))" }}
      />
    </svg>
  );
};

// ============================================================================
// 5. DESK-LAMP WARM LIGHT SWEEP OVER PAPER / DOSSIER
// ============================================================================
export const DeskLampLightSweep: React.FC<{ startFrame: number; duration?: number }> = ({
  startFrame,
  duration = 45,
}) => {
  const frame = useCurrentFrame();
  const p = quintic(frame, startFrame, duration);
  if (p <= 0.01 || p >= 0.99) return null;
  const x = interpolate(p, [0, 1], [-45, 135]);
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        pointerEvents: "none",
        background: `linear-gradient(112deg, transparent ${x - 22}%, rgba(255,244,214,0.34) ${x}%, transparent ${x + 22}%)`,
        mixBlendMode: "soft-light",
        zIndex: 25,
      }}
    />
  );
};

// ============================================================================
// 6. ANAMORPHIC OPTICAL LENS FLARE STREAK (HIGH-IMPACT DATA / REVEAL FLASH!)
// ============================================================================
export const OpticalLensFlare: React.FC<{ triggerFrame: number; tone?: "gold" | "red" }> = ({
  triggerFrame,
  tone = "gold",
}) => {
  const frame = useCurrentFrame();
  const local = frame - triggerFrame;
  if (local < -2 || local > 18) return null;
  const op = interpolate(local, [-2, 3, 18], [0, 0.85, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const sx = interpolate(local, [-2, 4, 18], [0.4, 1.25, 1.6], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const color = tone === "red" ? "255, 92, 74" : "245, 213, 130";
  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 62, justifyContent: "center", alignItems: "center", opacity: op }}>
      <div
        style={{
          width: 1080,
          height: 18,
          background: `radial-gradient(ellipse 50% 50% at 50% 50%, rgba(255,255,255,0.95) 0%, rgba(${color},0.7) 35%, transparent 80%)`,
          transform: `scaleX(${sx})`,
          filter: "blur(3px)",
          mixBlendMode: "screen",
        }}
      />
    </AbsoluteFill>
  );
};

// ============================================================================
// 7. RADAR SONAR RIPPLE PIN (WORLD MAP / TARGET LOCK)
// ============================================================================
export const RadarSonarPin: React.FC<{ x: number; y: number; active: boolean; color?: string }> = ({
  x,
  y,
  active,
  color = "#FF4D40",
}) => {
  const frame = useCurrentFrame();
  if (!active) return null;
  const r1 = 12 + ((frame * 1.6) % 44);
  const op1 = clamp01(1 - ((frame * 1.6) % 44) / 44) * 0.75;
  const r2 = 12 + (((frame + 14) * 1.6) % 44);
  const op2 = clamp01(1 - (((frame + 14) * 1.6) % 44) / 44) * 0.75;
  return (
    <g>
      <circle cx={x} cy={y} r={r1} fill="none" stroke={color} strokeWidth="2.5" opacity={op1} />
      <circle cx={x} cy={y} r={r2} fill="none" stroke={color} strokeWidth="2" opacity={op2} />
      <circle cx={x} cy={y} r="9" fill={color} />
      <circle cx={x} cy={y} r="3.5" fill="#FFFFFF" />
    </g>
  );
};
