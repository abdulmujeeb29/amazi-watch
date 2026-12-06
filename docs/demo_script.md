# AmaziWatch demo: recording script (about 1:38)

The demo replays what the trained Random Forest decided on simulated test days (Kigali-based network, rationing week, 24–27 June 2027). It does not run the model live. Every number on screen comes from `eval/outputs/table_main.csv` or the replay data.

## Open it

```bash
python3 -m http.server 8600 --directory demo/web
```

Then open http://localhost:8600. You can also double-click `demo/web/index.html`.

## Keys

| Key | What it does |
|---|---|
| `S` | Play the whole story (6 scenes, about 98 s) |
| `1`–`6` | Play one scene on its own. Each scene sets up its own starting state, so you can record it separately. |
| `←` `→` | Previous or next scene |
| `Esc` | Leave story mode |

Outside story mode: `Space` play/pause, `N` next alert, `C` confirm, `D` dismiss, `T` truth on/off, `R` results.

## Scenes

| # | Scene | Length | What happens on screen | On-screen captions (can double as voice-over) |
|---|---|---|---|---|
| 1 | Rationing | 16 s | All zones are lit, then the rationed ones drain away. The clock runs to Thursday 10:00. | "Kigali rations water. Every day, zones are switched on and off by schedule." → "To a simple alarm, every switch looks like a burst. AmaziWatch learned what normal looks like, with or without water, so it stays quiet." |
| 2 | A false alarm | 14 s | Weak alert in Nyarutarama (50%). Dismiss is pressed. The verdict reads "correct: false alarm". | "Thursday 11:00. A weak alert in Nyarutarama: 50% confident, and the readings match normal." → "The technician dismisses it, and is right. AmaziWatch advises; a person always makes the call." |
| 3 | The invisible burst | 16 s | A faint ripple appears in Kagugu/Fawe while the zone is dry. The clock fast-forwards through Friday. | "Thursday 20:00. A pipe bursts in Kagugu/Fawe, but the zone is rationed. No water: no flow, no pressure, nothing for any sensor to see." → "About 37% of bursts under rationing happen like this, so we report results with and without them." |
| 4 | Water returns | 24 s | Water refills Kagugu/Fawe. An alert fires at 71%, Confirm is pressed, Crew A drives out, and the burst heals at 04:00. | "Saturday, midnight. Water returns to Kagugu/Fawe, and the hidden burst finally shows itself." → "Within the hour, AmaziWatch flags Kagugu/Fawe: 71% confident, inflow 26.6 m³/h above normal." → "Confirmed. Crew A is dispatched to the zone." → "04:00. The burst is repaired and the zone settles back to normal." |
| 5 | The big one | 14 s | Large burst in Gacuriro. The flow chart spikes and pressure drops. 87%, confirmed. | "Saturday 18:00. A large burst in Gacuriro." → "Inflow up 60.8 m³/h, pressure down 12.7 m. 87% confident, and the right zone." → "Confirmed in seconds. A crew is on its way." |
| 6 | The results | 14 s | Results view: F1 bars and false-alarm bars for all 4 models. | "Over 200 unseen test days: F1 0.79 against 0.33 for a simple alarm, and 0.6 false-alarm hours a day instead of 7.3 under rationing." → "Under rationing: F1 0.48 on all bursts, 0.73 when the burst's zone had water." → "Built on JICA's Kigali network survey and WASAC's real rationing schedules. Simulated, so this shows feasibility. Next step: live sensors." |

Total: 16 + 14 + 16 + 24 + 14 + 14 = 98 s. That leaves about 10 s for a title card or intro before the 1:50 limit.

## Recording with Cap

1. Make the browser window wide (at least about 1000 px; full screen is best). In story mode on a wide window the alert panel with the charts sits beside the map, so the whole story fits in one frame. On a narrow window the panel goes below the map and gets cut off.
2. In Cap, choose "Window" or an area around the card. Turn off the system cursor if Cap allows it; the story never needs the mouse.
3. Click the page once so it has keyboard focus.
4. Record one clip per scene: start recording, press `1`, wait for "End · Esc to exit", stop. Then do the same with `2`, `3` and so on. Alternatively, press `S` once and record the whole run in one take.
5. Trim the first and last half-second of each clip in editing. Every scene starts from a clean state, so the cuts line up.

Voice-over tip: read the captions slightly paraphrased, or turn the captions into subtitles and leave the audio as music only.
