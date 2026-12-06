import React from "react";
import { AbsoluteFill, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Audio } from "@remotion/media";
import { Card, Cam } from "./Card";
import { Backdrop, Callout, clamp, EASE, Headline, INK, INTER, SERIF, BLUE } from "./ui";
import { CLIP, FPS, HAS_VO, sceneFrames, sceneStart, TOTAL, VO, VO_LEAD_FRAMES } from "./timeline";

const s = (x: number) => Math.round(x * FPS);
const MAP_KAGUGU = { fx: 0.31, fy: 0.49 };
const PANEL = { fx: 0.778, fy: 0.48 };

// ---------- scene 1: the question, then the card flies in
const Intro: React.FC<{ d: number }> = ({ d }) => {
  const frame = useCurrentFrame();
  const cardAt = s(5.6);
  const hOut = interpolate(frame, [cardAt - s(0.4), cardAt + s(0.4)], [1, 0], { ...clamp, easing: EASE });
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: hOut, scale: 1 + (1 - hOut) * 0.15, filter: `blur(${(1 - hOut) * 14}px)` }}>
        <Headline before="Rationing, or a" accent="burst?" size={130} delay={s(0.2)} />
        <div style={{ marginTop: 34, fontFamily: INTER, fontSize: 34, color: "#6b6d73", opacity: interpolate(frame, [s(1.2), s(1.8)], [0, 1], clamp) }}>
          When the tap runs dry in Kigali, nobody can tell.
        </div>
      </AbsoluteFill>
      <Sequence from={cardAt} durationInFrames={d - cardAt}>
        <Card clip={CLIP.rationing} durationInFrames={d - cardAt} enter="fly" cams={[{ t: 0, z: 1, fx: 0.5, fy: 0.5 }, { t: (d - cardAt) / FPS, z: 1.08, fx: 0.34, fy: 0.58 }]} />
        <Callout text="AmaziWatch tells them" accent="apart." from={d - cardAt - s(4.2)} to={d - cardAt} />
      </Sequence>
    </AbsoluteFill>
  );
};

// ---------- generic footage scene with camera moves and callouts
type CalloutSpec = { text: string; accent: string; from: number; to: number; pos?: "bl" | "tr" | "br" };
const Footage: React.FC<{ d: number; clip: readonly [number, number]; cams: (D: number) => Cam[]; callouts: (D: number) => CalloutSpec[] }> = ({ d, clip, cams, callouts }) => {
  const D = d / FPS;
  return (
    <AbsoluteFill>
      <Card clip={clip} durationInFrames={d} cams={cams(D)} />
      {callouts(D).map((c, i) => (
        <Callout key={i} text={c.text} accent={c.accent} from={s(c.from)} to={s(c.to)} pos={c.pos} />
      ))}
    </AbsoluteFill>
  );
};

// ---------- end card
const EndCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = interpolate(frame, [0, 0.8 * fps], [0, 1], { ...clamp, easing: EASE });
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 22, marginBottom: 40, opacity: p, scale: 0.9 + p * 0.1, filter: `blur(${(1 - p) * 10}px)` }}>
        <div style={{ width: 74, height: 74, borderRadius: 999, background: BLUE, display: "flex", alignItems: "center", justifyContent: "center", boxShadow: "0 16px 40px rgba(61,90,254,.35)" }}>
          <svg width="36" height="36" viewBox="0 0 24 24" fill="#fff"><path d="M12 2s7 7.6 7 12.5A7 7 0 0 1 5 14.5C5 9.6 12 2 12 2z" /></svg>
        </div>
        <div style={{ fontFamily: INTER, fontWeight: 700, fontSize: 78, letterSpacing: "-0.04em", color: INK }}>AmaziWatch</div>
      </div>
      <Headline before="Every drop," accent="watched." size={104} delay={s(0.5)} />
      <div style={{ marginTop: 40, fontFamily: INTER, fontSize: 26, color: "#8a8c92", opacity: interpolate(frame, [s(1.4), s(2)], [0, 1], clamp) }}>
        Built on JICA's North-Central Kigali pipe survey and WASAC rationing & repair data · 04-655 AI for Engineers, Group 9
      </div>
    </AbsoluteFill>
  );
};

const SCENES: React.FC<{ d: number }>[] = [
  Intro,
  ({ d }) => (
    <Footage
      d={d}
      clip={CLIP.falseAlarm}
      cams={(D) => [
        { t: 0, z: 1, fx: 0.5, fy: 0.5 },
        { t: D * 0.36, z: 1, fx: 0.5, fy: 0.5 },
        { t: D * 0.46, z: 1.85, ...PANEL },
        { t: D * 0.78, z: 1.85, fx: 0.778, fy: 0.52 },
        { t: D * 0.92, z: 1.05, fx: 0.5, fy: 0.5 },
      ]}
      callouts={(D) => [
        { text: "Real network: JICA survey ·", accent: "real schedules: WASAC", from: 0.3, to: D * 0.42 },
        { text: "Every reading vs.", accent: "normal.", from: D * 0.47, to: D * 0.85 },
      ]}
    />
  ),
  ({ d }) => (
    <Footage
      d={d}
      clip={CLIP.invisible}
      cams={(D) => [
        { t: 0, z: 1, fx: 0.5, fy: 0.5 },
        { t: D * 0.12, z: 1, fx: 0.5, fy: 0.5 },
        { t: D * 0.3, z: 2.2, ...MAP_KAGUGU },
        { t: D * 0.72, z: 2.3, ...MAP_KAGUGU },
        { t: D * 0.92, z: 1.05, fx: 0.4, fy: 0.55 },
      ]}
      callouts={(D) => [{ text: "Invisible when the zone is", accent: "dry.", from: D * 0.3, to: D * 0.86, pos: "br" }]}
    />
  ),
  ({ d }) => (
    <Footage
      d={d}
      clip={CLIP.returns}
      cams={(D) => [
        { t: 0, z: 1, fx: 0.5, fy: 0.5 },
        { t: D * 0.12, z: 1.65, fx: 0.33, fy: 0.5 },
        { t: D * 0.3, z: 1.65, fx: 0.33, fy: 0.5 },
        { t: D * 0.4, z: 1.7, ...PANEL },
        { t: D * 0.56, z: 1.7, ...PANEL },
        { t: D * 0.66, z: 1.3, fx: 0.32, fy: 0.52 },
        { t: D * 0.9, z: 1.35, fx: 0.32, fy: 0.5 },
        { t: D, z: 1.05, fx: 0.5, fy: 0.5 },
      ]}
      callouts={(D) => [
        { text: "Caught when the water", accent: "returns.", from: D * 0.14, to: D * 0.55 },
        { text: "Crew sent. Burst", accent: "fixed.", from: D * 0.66, to: D * 0.97, pos: "br" },
      ]}
    />
  ),
  ({ d }) => (
    <Footage
      d={d}
      clip={CLIP.bigOne}
      cams={(D) => [
        { t: 0, z: 1.1, fx: 0.5, fy: 0.5 },
        { t: D * 0.15, z: 1.85, fx: 0.778, fy: 0.5 },
        { t: D * 0.6, z: 1.85, fx: 0.778, fy: 0.52 },
        { t: D * 0.78, z: 1.6, fx: 0.4, fy: 0.6 },
        { t: D, z: 1.5, fx: 0.4, fy: 0.6 },
      ]}
      callouts={(D) => [{ text: "Right zone,", accent: "87% sure.", from: D * 0.2, to: D * 0.95 }]}
    />
  ),
  ({ d }) => (
    <Footage
      d={d}
      clip={CLIP.results}
      cams={(D) => [
        { t: 0, z: 1, fx: 0.5, fy: 0.5 },
        { t: D, z: 1.22, fx: 0.6, fy: 0.55 },
      ]}
      callouts={(D) => [
        { text: "F1, steady supply:", accent: "0.79 vs 0.33", from: D * 0.12, to: D * 0.55 },
        { text: "Rationing false alarms: 7.3 →", accent: "0.6 h/day", from: D * 0.58, to: D * 0.97 },
      ]}
    />
  ),
  () => <EndCard />,
];

// music sits low and dips further while the voice is speaking
const voiceActive = (f: number) =>
  sceneStart.some((st, i) => f >= st + VO_LEAD_FRAMES - 6 && f < st + VO_LEAD_FRAMES + Math.round(VO[i] * FPS) + 6);

export const Main: React.FC = () => {
  return (
    <AbsoluteFill style={{ background: "#ecebe7" }}>
      <Backdrop />
      {SCENES.map((Scene, i) => (
        <Sequence key={i} name={`Scene ${i + 1}`} from={sceneStart[i]} durationInFrames={sceneFrames[i]}>
          <Scene d={sceneFrames[i]} />
          {HAS_VO ? (
            <Sequence from={VO_LEAD_FRAMES}>
              <Audio src={staticFile(`vo/${i + 1}.mp3`)} />
            </Sequence>
          ) : null}
        </Sequence>
      ))}
      <Audio
        src={staticFile("music.mp3")}
        volume={(f) => {
          const base = HAS_VO && voiceActive(f) ? 0.16 : 0.42;
          const fadeIn = interpolate(f, [0, FPS * 1.5], [0, 1], clamp);
          const fadeOut = interpolate(f, [TOTAL - FPS * 3, TOTAL], [1, 0], clamp);
          return base * fadeIn * fadeOut;
        }}
      />
    </AbsoluteFill>
  );
};

export { SERIF };
