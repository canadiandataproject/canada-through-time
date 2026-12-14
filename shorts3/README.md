# Sprint Shorts engine (S1, Dec 2026)

See project doc claude/shorts-sprints.md. Needs: Kokoro TTS model in /home/claude/tts, tools/make_music.py + tools/make_bed_calm.py + audio/bed.wav copied next to build.py, /tmp/power.json (web/data/power/index.json from branch power-world) and /tmp/comp.json (web/data/explorer/components.json).

  STILLS=1 python3 build.py E1   # stills at each beat
  python3 build.py E1 E2         # full renders -> out/

Fonts: OFL (Anton, Permanent Marker is Apache-2.0, VT323, Climate Crisis, Overpass).
