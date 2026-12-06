// All timing for the AmaziWatch demo video lives here.
// Voice line durations (seconds) are measured from the ElevenLabs file; scenes are sized to fit them.
export const FPS = 30;

// Has the voice been split into public/vo/1.mp3 ... 7.mp3?
export const HAS_VO = true;

// duration of each spoken line in seconds (measured from public/vo/*.mp3, voice at 1.04x, natural pace)
export const VO = [14.276, 17.774, 9.86, 16.108, 9.59, 19.285, 5.037];
const LEAD = 0.3; // silence before each line
const TAIL = 0.8; // pause after each line so it sinks in

export const sceneSec = VO.map((d, i) => d + LEAD + TAIL + (i === VO.length - 1 ? 0.6 : 0)); // hold the end card
export const sceneFrames = sceneSec.map((s) => Math.round(s * FPS));
export const sceneStart = sceneFrames.map((_, i) => sceneFrames.slice(0, i).reduce((a, b) => a + b, 0));
export const TOTAL = sceneFrames.reduce((a, b) => a + b, 0);
export const VO_LEAD_FRAMES = Math.round(LEAD * FPS);

// source ranges in the recording (seconds) for each scene's footage
export const CLIP = {
  rationing: [1.5, 16.5],
  falseAlarm: [20.5, 33.5],
  invisible: [34, 51],
  returns: [51, 76],
  bigOne: [84.5, 96.5],
  results: [103.5, 121],
} as const;
