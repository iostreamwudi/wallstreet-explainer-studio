import React from "react";
import {
  AbsoluteFill,
  Img,
  Loop,
  Sequence,
  Video,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { BeatItem, FONTS, SAFE, THEME } from "../theme";

export interface VideoClipSpec {
  src: string;
  objectPosition?: string;
  loopFrames?: number;
  segmentFrames?: number;
}

export const SmoothVideoClip: React.FC<{
  src: string;
  startFrame: number;
  loopFrames?: number;
  objectPosition?: string;
  filter?: string;
  style?: React.CSSProperties;
}> = ({
  src,
  startFrame,
  loopFrames = 345,
  objectPosition = "50% 35%",
  filter = "brightness(0.96) contrast(1.04) saturate(1.05)",
  style,
}) => {
  return (
    <Sequence from={Math.max(0, startFrame)} layout="none">
      <Loop durationInFrames={loopFrames} layout="none">
        <Video
          src={staticFile(src)}
          muted
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition,
            filter,
            ...style,
          }}
        />
      </Loop>
    </Sequence>
  );
};

export const CinematicVideoBackdrop: React.FC<{
  src?: string;
  clips?: VideoClipSpec[];
  startFrame: number;
  mode?: "crisp" | "balanced" | "moody";
  objectPosition?: string;
  loopFrames?: number;
  tint?: "none" | "warm" | "red";
}> = ({
  src,
  clips,
  startFrame,
  mode = "crisp",
  objectPosition = "50% 35%",
  loopFrames = 345,
  tint = "none",
}) => {
  const filterStr =
    mode === "crisp"
      ? "brightness(0.96) contrast(1.04) saturate(1.05)"
      : mode === "balanced"
      ? "brightness(0.76) contrast(1.06) saturate(0.98)"
      : "brightness(0.44) contrast(1.14) saturate(0.36)";

  const scrimBg =
    mode === "crisp"
      ? "linear-gradient(180deg, rgba(10,10,10,0.44) 0%, rgba(10,10,10,0.0) 16%, rgba(10,10,10,0.0) 60%, rgba(10,10,10,0.78) 76%, rgba(10,10,10,0.92) 100%)"
      : mode === "balanced"
      ? "linear-gradient(180deg, rgba(12,11,10,0.48) 0%, rgba(12,11,10,0.14) 26%, rgba(12,11,10,0.18) 60%, rgba(12,11,10,0.82) 76%, rgba(12,11,10,0.95) 100%)"
      : tint === "red"
      ? "radial-gradient(ellipse 85% 50% at 50% 35%, rgba(232,90,60,0.16) 0%, transparent 72%), linear-gradient(180deg, rgba(18,15,13,0.62) 0%, rgba(18,15,13,0.4) 42%, rgba(16,14,12,0.92) 80%, rgba(14,12,10,0.98) 100%)"
      : "linear-gradient(180deg, rgba(18,15,13,0.6) 0%, rgba(18,15,13,0.38) 42%, rgba(16,14,12,0.92) 80%, rgba(14,12,10,0.98) 100%)";

  const clipList: VideoClipSpec[] = clips && clips.length > 0
    ? clips
    : src ? [{ src, objectPosition, loopFrames, segmentFrames: 900 }] : [];

  // Sequence each clip back-to-back smoothly so long shots cut cleanly across multiple real angles!
  let cursor = Math.max(0, startFrame);
  const renderedClips = clipList.map((c, idx) => {
    const segDur = c.segmentFrames ?? 310;
    const isLast = idx === clipList.length - 1;
    const fromF = cursor;
    cursor += segDur;
    return (
      <Sequence
        key={`${c.src}-${idx}`}
        from={fromF}
        durationInFrames={isLast ? undefined : segDur}
      >
        <Loop durationInFrames={c.loopFrames ?? 345}>
          <Video
            src={staticFile(c.src)}
            muted
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: c.objectPosition ?? objectPosition,
              filter: filterStr,
            }}
          />
        </Loop>
      </Sequence>
    );
  });

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#11100E" }}>
      {renderedClips}
      <AbsoluteFill style={{ background: scrimBg, pointerEvents: "none" }} />
    </AbsoluteFill>
  );
};

// ============================================================================
// 2. REAL PHOTO B-ROLL BACKDROP (living Ken Burns push + slight parallax drift + grading)
// ============================================================================
export const CinematicPhotoBackdrop: React.FC<{
  src: string;
  brightness?: number;
  saturate?: number;
  blurPx?: number;
  startScale?: number;
  endScale?: number;
  panX?: [number, number];
  objectPosition?: string;
  durationFrames?: number;
  scrimTop?: number;
  scrimMid?: number;
  scrimBottom?: number;
  tint?: "warm" | "red" | "gold";
}> = ({
  src,
  brightness = 0.46,
  saturate = 0.35,
  blurPx = 0,
  startScale = 1.04,
  endScale = 1.16,
  panX = [0, -18],
  objectPosition = "50% 35%",
  durationFrames = 420,
  scrimTop = 0.72,
  scrimMid = 0.48,
  scrimBottom = 0.94,
  tint = "warm",
}) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, durationFrames], [startScale, endScale], {
    extrapolateRight: "clamp",
  });
  const tx = interpolate(frame, [0, durationFrames], panX, {
    extrapolateRight: "clamp",
  });
  const tintGrad =
    tint === "red"
      ? "radial-gradient(ellipse 85% 48% at 50% 30%, rgba(232,90,60,0.18) 0%, transparent 70%)"
      : "radial-gradient(ellipse 85% 48% at 50% 30%, rgba(229,183,88,0.14) 0%, transparent 70%)";

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#14110E" }}>
      <Img
        src={staticFile(src)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          objectPosition,
          transform: `scale(${scale}) translateX(${tx}px)`,
          filter: `saturate(${saturate}) contrast(1.16) brightness(${brightness})${blurPx > 0 ? ` blur(${blurPx}px)` : ""}`,
        }}
      />
      <AbsoluteFill
        style={{
          background: `${tintGrad}, linear-gradient(180deg, rgba(20,17,14,${scrimTop}) 0%, rgba(20,17,14,${scrimMid}) 38%, rgba(20,17,14,${scrimBottom}) 75%, rgba(16,14,12,0.98) 100%)`,
        }}
      />
    </AbsoluteFill>
  );
};

// ============================================================================

// ============================================================================
export const CircuitOverlay: React.FC<{ opacity?: number }> = ({ opacity = 0.14 }) => {
  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity }}>
      <svg width="1080" height="1920" viewBox="0 0 1080 1920">
        <defs>
          <pattern id="pcbTrace" width="180" height="180" patternUnits="userSpaceOnUse">
            <path
              d="M0 40 H60 L85 65 H180 M40 0 V90 L65 115 V180 M120 0 V45 L145 70 H180 M0 135 H55 L75 155 H140"
              fill="none"
              stroke="#E5B758"
              strokeWidth="1.2"
              strokeOpacity="0.55"
            />
            <rect x="57" y="37" width="6" height="6" fill="#E5B758" fillOpacity="0.65" />
            <circle cx="85" cy="65" r="3.5" fill="none" stroke="#E5B758" strokeWidth="1.2" />
            <rect x="62" y="112" width="6" height="6" fill="#E5B758" fillOpacity="0.6" />
            <circle cx="145" cy="70" r="3" fill="#E5B758" fillOpacity="0.55" />
          </pattern>
        </defs>
        <rect width="1080" height="1920" fill="url(#pcbTrace)" />
      </svg>
    </AbsoluteFill>
  );
};

// ============================================================================

// ============================================================================
export const TiltedStampImpact: React.FC<{
  bgBigText: string;
  stampText: string;
  enterFrame: number;
  tone?: "red" | "gold";
}> = ({ bgBigText, stampText, enterFrame, tone = "red" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - enterFrame);
  const stampPop = spring({
    frame: Math.max(0, local - 6),
    fps,
    config: { damping: 12, stiffness: 210, mass: 0.75 },
  });
  const bgPop = spring({
    frame: local,
    fps,
    config: { damping: 16, stiffness: 130 },
  });
  const color = tone === "red" ? THEME.red : THEME.gold;

  return (
    <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", padding: "18px 0" }}>
      {/* Tilted burnt-orange / red double-bordered rubber stamp */}
      <div
        style={{
          zIndex: 2,
          padding: "10px 30px",
          border: `5px solid ${color}`,
          background: "rgba(20, 14, 12, 0.78)",
          boxShadow: `0 18px 46px rgba(0,0,0,0.65), 0 0 28px ${tone === "red" ? "rgba(232,90,60,0.32)" : THEME.goldGlow}`,
          transform: `rotate(-5.5deg) translateY(22px) scale(${interpolate(stampPop, [0, 1], [1.45, 1])})`,
          opacity: stampPop,
        }}
      >
        <span
          style={{
            fontFamily: FONTS.display,
            fontSize: 72,
            color,
            letterSpacing: 4,
            lineHeight: 1.0,
          }}
        >
          {stampText}
        </span>
      </div>

      {/* Colossal translucent white impact text overlapping behind/below */}
      <div
        style={{
          zIndex: 3,
          marginTop: -6,
          fontFamily: FONTS.display,
          fontSize: 136,
          color: "rgba(255, 252, 245, 0.88)",
          letterSpacing: 4,
          lineHeight: 0.98,
          textShadow: "0 16px 42px rgba(0,0,0,0.85)",
          transform: `scale(${interpolate(bgPop, [0, 1], [0.88, 1])})`,
          opacity: bgPop,
        }}
      >
        {bgBigText}
      </div>
    </div>
  );
};

// ============================================================================

// ============================================================================
export const MetallicHeroNumber: React.FC<{
  valueText: string;
  unitText?: string;
  sourceTag: string;
  headlineText: string;
  subMeta?: string;
  enterFrame: number;
  tone?: "gold" | "blue" | "red";
}> = ({ valueText, unitText = "", sourceTag, headlineText, subMeta, enterFrame, tone = "gold" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - enterFrame);
  const pop = spring({
    frame: local,
    fps,
    config: { damping: 14, stiffness: 140 },
  });
  const barPop = spring({
    frame: Math.max(0, local - 10),
    fps,
    config: { damping: 16, stiffness: 145 },
  });
  const shimmerPos = interpolate(local, [0, 90], [-40, 140]);

  const grad =
    tone === "blue"
      ? `linear-gradient(125deg, #FFFFFF 0%, #8FD3FE 32%, #FFFFFF 48%, #5CA8F6 70%, #E7F4FF 100%)`
      : tone === "red"
      ? `linear-gradient(125deg, #FFF5F2 0%, #FF8B73 35%, #FFFFFF 52%, #E85A3C 75%, #FFD7CE 100%)`
      : `linear-gradient(125deg, #FFFDF5 0%, #F5D582 32%, #FFFFFF 50%, #D9A13B 74%, #FFF3CE 100%)`;

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 26, width: "100%" }}>
      <div
        style={{
          display: "flex",
          alignItems: "baseline",
          justifyContent: "center",
          transform: `skewX(-8deg) scale(${interpolate(pop, [0, 1], [0.82, 1])})`,
          opacity: pop,
          filter: "drop-shadow(0 18px 36px rgba(0,0,0,0.85))",
        }}
      >
        <span
          style={{
            fontFamily: FONTS.num,
            fontSize: 186,
            lineHeight: 0.9,
            letterSpacing: 4,
            backgroundImage: grad,
            backgroundSize: "200% 100%",
            backgroundPosition: `${shimmerPos}% 50%`,
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
          }}
        >
          {valueText}
        </span>
        {unitText ? (
          <span
            style={{
              fontFamily: FONTS.display,
              fontSize: 108,
              lineHeight: 0.9,
              marginLeft: 10,
              color: "transparent",
              WebkitTextStroke: `3px ${tone === "red" ? THEME.red : THEME.gold}`,
            }}
          >
            {unitText}
          </span>
        ) : null}
      </div>

      {/* Source tag and headline */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 10,
          width: "100%",
          opacity: barPop,
          transform: `translateY(${interpolate(barPop, [0, 1], [24, 0])}px)`,
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "stretch",
            boxShadow: "0 20px 50px rgba(0,0,0,0.7)",
            maxWidth: "96%",
          }}
        >
          <div
            style={{
              background: tone === "red" ? THEME.red : THEME.gold,
              color: "#14110E",
              fontFamily: FONTS.sans,
              fontSize: 28,
              fontWeight: 800,
              padding: "12px 22px",
              display: "flex",
              alignItems: "center",
              whiteSpace: "nowrap",
            }}
          >
            {sourceTag}
          </div>
          <div
            style={{
              background: "#FAF8F4",
              color: "#14110E",
              fontFamily: FONTS.sans,
              fontSize: 29,
              fontWeight: 800,
              padding: "12px 26px",
              display: "flex",
              alignItems: "center",
            }}
          >
            {headlineText}
          </div>
        </div>
        {subMeta ? (
          <div
            style={{
              fontFamily: FONTS.mono,
              fontSize: 20,
              color: "rgba(247,244,238,0.78)",
              textShadow: "0 2px 8px rgba(0,0,0,0.9)",
            }}
          >
            {subMeta}
          </div>
        ) : null}
      </div>
    </div>
  );
};

// ============================================================================
// 6. REAL NEWS PAGE SPOTLIGHT CUTOUT (Blurred real webpage + crisp bright white spotlight strip!)
// ============================================================================
export const RealNewsSpotlightCard: React.FC<{
  imageSrc: string;
  publication: string;
  date: string;
  spotlightText: string;
  accent?: "gold" | "red";
  enterFrame?: number;
  cropY?: string;
}> = ({
  imageSrc,
  publication,
  date,
  spotlightText,
  accent = "gold",
  enterFrame = 0,
  cropY = "20%",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({
    frame: Math.max(0, frame - enterFrame),
    fps,
    config: { damping: 16, stiffness: 130 },
  });
  const stripPop = spring({
    frame: Math.max(0, frame - enterFrame - 8),
    fps,
    config: { damping: 14, stiffness: 155 },
  });
  const highlightSweep = interpolate(frame - enterFrame - 12, [0, 26], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        borderRadius: 18,
        overflow: "visible",
        boxShadow: "0 28px 70px rgba(0,0,0,0.75)",
        opacity: pop,
        transform: `perspective(1100px) rotateX(${interpolate(pop, [0, 1], [6, 1.5])}deg) translateY(${interpolate(pop, [0, 1], [32, 0])}px)`,
      }}
    >
      {/* Keep the original page visible behind the quotation. */}
      <div
        style={{
          position: "relative",
          height: 360,
          borderRadius: 18,
          overflow: "hidden",
          border: `1px solid rgba(255,255,255,0.14)`,
          background: "#E8E4DC",
        }}
      >
        <Img
          src={staticFile(imageSrc)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition: `50% ${cropY}`,
            filter: "blur(3.2px) brightness(0.42) contrast(1.08)",
            transform: `scale(1.04)`,
          }}
        />
        {/* Publication badge pinned top-left */}
        <div
          style={{
            position: "absolute",
            top: 16,
            left: 18,
            right: 18,
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
          }}
        >
          <span
            style={{
              background: accent === "red" ? THEME.red : THEME.gold,
              color: "#14110E",
              fontFamily: FONTS.mono,
              fontSize: 18,
              fontWeight: 800,
              padding: "5px 14px",
              borderRadius: 6,
              letterSpacing: 1,
            }}
          >
            {publication}
          </span>
          <span
            style={{
              background: "rgba(20,17,14,0.75)",
              color: "#DDD5C9",
              fontFamily: FONTS.mono,
              fontSize: 17,
              padding: "4px 12px",
              borderRadius: 6,
            }}
          >
            {date}
          </span>
        </div>
      </div>

      {/* Crisp bright white popped-out spotlight cutout strip with animated gold/red accent bar */}
      <div
        style={{
          position: "absolute",
          left: -14,
          right: -14,
          top: "44%",
          transform: `translateY(-50%) scale(${interpolate(stripPop, [0, 1], [0.92, 1.01])})`,
          opacity: stripPop,
          background: "#FFFFFF",
          borderRadius: 12,
          padding: "22px 28px",
          borderLeft: `9px solid ${accent === "red" ? THEME.red : THEME.gold}`,
          boxShadow: "0 24px 56px rgba(0,0,0,0.8)",
        }}
      >
        {/* Subtle sweeping highlighter underline behind text */}
        <div
          style={{
            position: "relative",
            fontFamily: FONTS.sans,
            fontSize: 28,
            fontWeight: 800,
            lineHeight: 1.44,
            color: "#14110E",
          }}
        >
          {spotlightText}
        </div>
        <div
          style={{
            marginTop: 10,
            height: 4,
            width: `${highlightSweep}%`,
            borderRadius: 2,
            background: accent === "red" ? THEME.red : THEME.gold,
          }}
        />
      </div>
    </div>
  );
};

// ============================================================================
// 7. TOP 3-ACT BREADCRUMB, SUBTITLES, TAG PILL, PROGRESSIVE QUOTE, LIGHT LEAK WIPE
// ============================================================================
export const TopActBreadcrumb: React.FC<{
  activeAct: number;
  acts: { id: number; code: string; label: string }[];
  subLabel?: string;
}> = ({ activeAct, acts, subLabel }) => {
  if (activeAct <= 0) return null;

  return (
    <div
      style={{
        position: "absolute",
        top: SAFE.topBreadcrumbY,
        left: SAFE.padX,
        right: SAFE.padX,
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        borderBottom: `1px solid rgba(247,244,238,0.12)`,
        paddingBottom: 14,
        zIndex: 45,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 26 }}>
        {acts.map((a) => {
          const isActive = a.id === activeAct;
          const isPast = a.id < activeAct;
          return (
            <div
              key={a.id}
              style={{
                position: "relative",
                display: "flex",
                alignItems: "baseline",
                gap: 8,
                paddingBottom: 5,
              }}
            >
              <span
                style={{
                  fontFamily: FONTS.mono,
                  fontSize: 22,
                  fontWeight: 700,
                  color: isActive ? THEME.gold : isPast ? "#A49B8E" : THEME.textDim,
                  letterSpacing: 1,
                }}
              >
                {a.code}
              </span>
              {isActive && (
                <span
                  style={{
                    fontFamily: FONTS.sans,
                    fontSize: 24,
                    fontWeight: 700,
                    color: THEME.textPure,
                    textShadow: "0 2px 10px rgba(0,0,0,0.8)",
                  }}
                >
                  {a.label}
                </span>
              )}
              {isActive && (
                <div
                  style={{
                    position: "absolute",
                    left: 0,
                    right: 0,
                    bottom: -15,
                    height: 3,
                    borderRadius: 2,
                    background: `linear-gradient(90deg, #F5D582 0%, ${THEME.gold} 100%)`,
                    boxShadow: `0 0 14px ${THEME.goldGlow}`,
                  }}
                />
              )}
            </div>
          );
        })}
      </div>
      {subLabel ? (
        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: 19,
            fontWeight: 700,
            color: THEME.gold,
            background: "rgba(20,17,14,0.72)",
            border: `1px solid ${THEME.borderGold}`,
            padding: "5px 14px",
            borderRadius: 999,
          }}
        >
          {subLabel}
        </div>
      ) : null}
    </div>
  );
};

export const SubtitleOverlay: React.FC<{ beats: BeatItem[] }> = ({ beats }) => {
  const frame = useCurrentFrame();

  let activeChunkText = "";
  let activeSource = "";
  let chunkAge = 0;

  for (const b of beats) {
    if (frame >= b.startFrame - 2 && frame <= b.endFrame + 6) {
      activeSource = b.source;
      for (const c of b.chunks) {
        if (frame >= c.startFrame - 1 && frame <= c.endFrame + 2) {
          activeChunkText = c.text;
          chunkAge = Math.max(0, frame - c.startFrame);
          break;
        }
      }
      if (!activeChunkText && b.chunks.length > 0 && frame <= b.endFrame + 3) {
        const last = b.chunks[b.chunks.length - 1];
        activeChunkText = last.text;
        chunkAge = Math.max(0, frame - last.startFrame);
      }
      break;
    }
  }

  if (!activeChunkText) return null;

  const opacity = interpolate(chunkAge, [0, 3], [0, 1], { extrapolateRight: "clamp" });
  const translateY = interpolate(chunkAge, [0, 4], [7, 0], { extrapolateRight: "clamp" });

  return (
    <div
      style={{
        position: "absolute",
        top: SAFE.subtitleY + 24,
        left: 44,
        right: 44,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        textAlign: "center",
        zIndex: 65,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          fontFamily: FONTS.sans,
          fontSize: 38,
          fontWeight: 800,
          lineHeight: 1.36,
          color: THEME.textPure,
          textShadow: "0 4px 20px rgba(0,0,0,0.96), 0 1px 6px rgba(0,0,0,0.98)",
          letterSpacing: 0.4,
          maxWidth: 960,
          textWrap: "balance" as any,
          opacity,
          transform: `translateY(${translateY}px)`,
        }}
      >
        {activeChunkText}
      </div>
      {activeSource ? (
        <div
          style={{
            marginTop: 16,
            fontFamily: FONTS.sans,
            fontSize: 20,
            fontWeight: 400,
            color: "#9B9387",
            textShadow: "0 2px 8px rgba(0,0,0,0.9)",
            letterSpacing: 0.3,
          }}
        >
          {activeSource}
        </div>
      ) : null}
    </div>
  );
};

// Warm Amber Optical Light-Leak + Diagonal Shutter Wipe between Major Acts
export const DiagonalGoldWipe: React.FC<{ triggerFrame: number }> = ({ triggerFrame }) => {
  const frame = useCurrentFrame();
  const local = frame - triggerFrame;
  if (local < -2 || local > 20) return null;

  const progress = interpolate(local, [0, 18], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const xPercent = interpolate(progress, [0, 1], [-145, 145]);
  const alpha = interpolate(local, [0, 4, 14, 19], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const flareOpacity = interpolate(local, [0, 7, 16], [0, 0.55, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ pointerEvents: "none", zIndex: 85, overflow: "hidden" }}>
      {/* Warm film light-leak bloom */}
      <AbsoluteFill
        style={{
          opacity: flareOpacity,
          background:
            "radial-gradient(ellipse 100% 60% at 50% 45%, rgba(245,213,130,0.55) 0%, rgba(232,140,60,0.25) 45%, transparent 78%)",
          mixBlendMode: "screen",
        }}
      />
      <div
        style={{
          position: "absolute",
          top: "-25%",
          bottom: "-25%",
          width: "54%",
          left: `${xPercent}%`,
          opacity: alpha,
          transform: "skewX(-18deg)",
          background: `linear-gradient(90deg, transparent 0%, rgba(20,17,14,0.96) 20%, #14110E 78%, #F5D582 95%, transparent 100%)`,
          boxShadow: `0 0 70px ${THEME.goldGlow}`,
        }}
      />
    </AbsoluteFill>
  );
};

export const TagPill: React.FC<{
  label: string;
  tone?: "gold" | "red" | "dark";
  delayFrames?: number;
}> = ({ label, tone = "gold", delayFrames = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({
    frame: Math.max(0, frame - delayFrames),
    fps,
    config: { damping: 16, stiffness: 165, mass: 0.8 },
  });

  const bg =
    tone === "red"
      ? THEME.red
      : tone === "dark"
      ? "rgba(26, 22, 18, 0.85)"
      : "linear-gradient(135deg, #F5D582 0%, #C99436 100%)";
  const fg = tone === "dark" ? THEME.gold : "#14110E";

  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        padding: "8px 20px",
        borderRadius: 9,
        background: bg,
        border: tone === "dark" ? `1px solid ${THEME.borderGold}` : "none",
        color: fg,
        fontFamily: FONTS.sans,
        fontSize: 22,
        fontWeight: 800,
        letterSpacing: 1,
        boxShadow: "0 10px 26px rgba(0,0,0,0.45)",
        transform: `scale(${interpolate(s, [0, 1], [0.85, 1])})`,
        opacity: s,
      }}
    >
      {label}
    </div>
  );
};

export const DirectFootageQuote: React.FC<{
  eyebrow: string;
  lines: { text: string; highlight?: string; activateAtFrame: number }[];
  accent?: "gold" | "red";
}> = ({ eyebrow, lines, accent = "gold" }) => {
  const frame = useCurrentFrame();
  const colorAccent = accent === "red" ? THEME.red : THEME.gold;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18, width: "100%" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <div style={{ width: 10, height: 10, background: colorAccent, borderRadius: 2 }} />
        <span
          style={{
            fontFamily: FONTS.sans,
            fontSize: 22,
            fontWeight: 700,
            color: colorAccent,
            letterSpacing: 1,
            textShadow: "0 2px 10px rgba(0,0,0,0.9)",
          }}
        >
          {eyebrow}
        </span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {lines.map((line, i) => {
          const isLit = frame >= line.activateAtFrame;
          const parts =
            line.highlight && line.text.includes(line.highlight)
              ? line.text.split(line.highlight)
              : null;
          return (
            <div
              key={i}
              style={{
                fontFamily: FONTS.display,
                fontSize: 54,
                lineHeight: 1.24,
                color: isLit ? THEME.textPure : "rgba(255,255,255,0.28)",
                textShadow: "0 8px 28px rgba(0,0,0,0.92)",
                letterSpacing: 1,
                transition: "color 150ms ease",
              }}
            >
              {parts ? (
                <>
                  {parts[0]}
                  <span style={{ color: isLit ? colorAccent : "rgba(229,183,88,0.28)" }}>
                    {line.highlight}
                  </span>
                  {parts[1]}
                </>
              ) : (
                line.text
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
