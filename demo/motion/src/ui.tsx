import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadSerif } from "@remotion/google-fonts/InstrumentSerif";

export const { fontFamily: INTER } = loadInter("normal", { weights: ["400", "500", "600", "700"], subsets: ["latin"] });
export const { fontFamily: SERIF } = loadSerif("italic", { weights: ["400"], subsets: ["latin"] });

export const INK = "#141518";
export const BLUE = "#3d5afe";
export const EASE = Easing.bezier(0.16, 1, 0.3, 1);
export const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Soft paper background with a slowly drifting halftone dot grid (nods to the dot map in the app).
export const Backdrop: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "radial-gradient(120% 90% at 50% 40%, #f4f3f0 0%, #e6e4df 100%)" }}>
      <AbsoluteFill
        style={{
          opacity: 0.55,
          backgroundImage: "radial-gradient(circle, rgba(20,21,24,.13) 1.4px, transparent 1.6px)",
          backgroundSize: "26px 26px",
          backgroundPosition: `${frame * 0.25}px ${frame * 0.12}px`,
          maskImage: "radial-gradient(70% 70% at 50% 50%, transparent 35%, #000 100%)",
          WebkitMaskImage: "radial-gradient(70% 70% at 50% 50%, transparent 35%, #000 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

// "Rationing, or a *burst*?" style headline: plain words + one italic serif accent.
export const Headline: React.FC<{ before: string; accent: string; after?: string; size?: number; delay?: number }> = ({
  before,
  accent,
  after = "",
  size = 120,
  delay = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = [...before.split(" ").filter(Boolean).map((w) => ({ w, a: false })), { w: accent, a: true }];
  if (after) words.push(...after.split(" ").filter(Boolean).map((w) => ({ w, a: false })));
  return (
    <div style={{ fontFamily: INTER, fontWeight: 600, fontSize: size, letterSpacing: "-0.035em", color: INK, textAlign: "center", lineHeight: 1.05 }}>
      {words.map(({ w, a }, i) => {
        const t0 = delay + i * 0.09 * fps;
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              marginRight: "0.24em",
              fontFamily: a ? SERIF : INTER,
              fontWeight: a ? 400 : 600,
              color: a ? BLUE : INK,
              fontSize: a ? size * 1.12 : size,
              opacity: interpolate(frame, [t0, t0 + 0.5 * fps], [0, 1], { ...clamp, easing: EASE }),
              translate: interpolate(frame, [t0, t0 + 0.7 * fps], ["0px 40px", "0px 0px"], { ...clamp, easing: EASE }),
              filter: `blur(${interpolate(frame, [t0, t0 + 0.5 * fps], [12, 0], { ...clamp, easing: EASE })}px)`,
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

// Dark pill caption that slides in over the footage, e.g. "Invisible when the zone is *dry*."
export const Callout: React.FC<{ text: string; accent: string; from: number; to: number; pos?: "bl" | "tr" | "br" }> = ({
  text,
  accent,
  from,
  to,
  pos = "bl",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const inP = interpolate(frame, [from, from + 0.6 * fps], [0, 1], { ...clamp, easing: EASE });
  const outP = interpolate(frame, [to - 0.4 * fps, to], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });
  const place: React.CSSProperties =
    pos === "bl" ? { left: 90, bottom: 80 } : pos === "br" ? { right: 90, bottom: 80 } : { right: 90, top: 80 };
  return (
    <div
      style={{
        position: "absolute",
        ...place,
        padding: "22px 34px",
        borderRadius: 999,
        background: "rgba(20,21,24,.92)",
        color: "#fff",
        fontFamily: INTER,
        fontWeight: 600,
        fontSize: 46,
        letterSpacing: "-0.02em",
        boxShadow: "0 24px 60px rgba(0,0,0,.28)",
        opacity: inP * (1 - outP),
        translate: `0px ${(1 - inP) * 30 + outP * -14}px`,
        scale: 0.94 + inP * 0.06,
        filter: `blur(${(1 - inP) * 8 + outP * 6}px)`,
      }}
    >
      {text}{" "}
      <span style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 54, color: "#9db0ff" }}>{accent}</span>
    </div>
  );
};
