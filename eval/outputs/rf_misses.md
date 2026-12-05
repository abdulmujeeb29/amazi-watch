# What the Random Forest misses and why

Simulated Kigali-based network, test days only. Feasibility under Kigali-like conditions, not validation on WASAC's live network.

- Steady supply: the Random Forest finds 88% of the 155 test bursts. It finds 100% of large leaks but 85% of small ones.
- The 18 missed bursts have a median leak flow of 0.6 m3/h against 3.1 m3/h for the found ones, and last 1.8 h against 8.3 h. Small and short leaks sit inside the normal hour-to-hour noise of the block meters.
- Rationing: 59% of bursts are found overall, but 37% of events happen in a zone that was off for their whole life and leave no signal, so nobody could find them from sensors. Among bursts that were visible at some hour, the Random Forest finds 82%.
- False alarms in rationing runs: 115 alarm hours in 200 days. 17% are in the first or last hour of a burst (burst active for under 30 min, so labelled 'none'), 10% more are within 3 h after a burst ended, and 16% fall in the first 3 hours of a day (zones switching).
- Zone mix-ups in steady supply: the weakest zone is Nyarutarama (right zone in 60% of its burst hours); of its 171 burst hours, 51 got no alarm and 14 were named 'Gisozi'.
- Caveat: block meters in the simulation see a burst strongly (simplified 3-node blocks). Real networks will be harder.
