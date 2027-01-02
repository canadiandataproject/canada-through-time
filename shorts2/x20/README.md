# 20-concept test (from Dec 16 2026)

Plan: project doc claude/shorts-adapt-plan.md

rewind.py + beat.py = #1 "Edmonton: black or orange?". Run in a folder holding edmonton.png, edmonton_relief.png, edmonton_water.png and sprawl.json (as s.json) from web/data/sprawl, and FunnelSans-Variable.ttf (as FunnelSans.ttf) from shorts2/fonts, all on branch world-cities.

europe_pack.py + europe_render.py = #2 "How many European countries fit inside Canada?" (YouTube, 16 s).
`python3 europe_pack.py 100` writes packed_up.json + missing.json (seeded restarts; best = most countries placed, upright, 8 km grid).
`python3 europe_render.py` needs flag-icons SVGs (`npm pack flag-icons`, unpacked to /tmp/flags) and Anton + Overpass fonts installed; music: tools/make_music.py pulse 16.

pei_pack.py + pei_render.py = #9 "How many P.E.I.s fit in Alberta?" (YouTube, 14 s). Natural Earth 1:10m admin-1, 2 km grid, upright.

states_pack.py + states_render.py = X21 "How many U.S. states fit inside Canada?" (YouTube, 16 s; render reads /home/claude/x21/packed_up.json).
vs_edm_cgy.py = X04 Edmonton vs Calgary (TikTok, 18 s); inputs from web/data/sprawl on world-cities (edmonton*, calgary*, sprawl.json as s.json).

texas_pack.py/texas_search.py/texas_render.py = X22 "How many Texases fit inside Canada?" (YouTube). europe_render_tiktok.py = X02T TikTok cut of X02 (adds "Could you fit Germany in?" end card, 17.5 s).

germany_pack.py/germany_search.py/germany_render.py = X23 "How many Germanys fit inside Canada?" (YouTube, 15.5 s; 10 fit, ratio 27.8). Music: tools/make_music.py (explorer-cleanup) pulse 15.5 with hits 10.8,12.8.
vs_ssk_rgn.py = X04B Saskatoon vs Regina (TikTok, 18 s; same 32 km square). Inputs from web/data/sprawl on world-cities (saskatoon*, regina*, sprawl.json as s.json); music beat.py.

world_pack.py/world_render.py = X25 "How many countries fit inside Canada?" (YouTube, 13.6 s; 106 of 194; packing saved as world_packed_106.json, render reads packed_106.json). Music: make_music.py pulse 13.6 with hits 0.9,11.3, mixed with pops.wav.

fill_area.py = X27 Hudson Bay (default) and X28 Baffin Island (BOX=baffin) and X29 Moon (BOX=moon), YouTube, 15 s. Area fill: flag tiles with each country's exact area, smallest first, no gaps, live count and % full. Run in a folder with SR_50M.tif (world-cities data/raw/naturalearth) and ne_10m_geography_marine_polys.geojson (nvkelso/natural-earth-vector); flag-icons in /tmp/flags. Audio: make_music.py pulse 15 + pops_<box>.wav.
vs_tor_mtl.py = X26 Toronto vs Montréal (TikTok, 16 s). rewind_van.py = X01V Vancouver black or orange (TikTok, 19 s).

fill_area.py BOX=baffin is now v3 (X28): answer hidden at the start, bigger island, ring top right. Audio track reused from v2 (same timing).
eliminate.py = X30 "Your country is OUT if it's smaller than..." (YouTube, 15 s). globe.py = X31 "What's straight east of Edmonton?" (TikTok, 16 s). Inputs in each file's header. Music: make_music.py pulse 15 with hits 1.3,3.3,5.3,7.3,9.2,12.7 (X30); beat.py with D=16 (X31). SR_50M.tif comes from world-cities and isn't committed on main.
vs_edm_van.py = X32 Edmonton vs Vancouver (TikTok, 14.5 s). Inputs from web/data/sprawl on world-cities (edmonton*, vancouver*, sprawl.json as s.json); music beat.py with D=14.5. Winner hidden at the start, score = land added.
fill_area.py BOX=moon is now v3 (X29): answer hidden at the start, faster early fill (QUICK=.10). The moon no longer needs the marine polygons file. Audio: make_music.py pulse 15 + pops2_moon.wav, loudnorm to -14 LUFS (v2 was clipping).
flag_globe/ = X34 "Your country vanishes if its flag has..." (YouTube, 15 s). classify.py + cls2.py sort 195 flags by colour (flag-icons 7.10, rsvg-convert), flag_globe.py renders a spinning globe (header lists inputs and judgment calls). Music: make_music.py pulse 15 with hits 1.3,3.3,5.3,7.3,9.2,13.2 at 0.55 + fx_globe.wav at 0.8, loudnorm -14 LUFS.
vs_cgy_wpg.py = X35 Calgary vs Winnipeg (TikTok, 14.5 s): goal bar, "Has Calgary added a Winnipeg since 1975?". Inputs like X32; music beat.py with D=14.5.
new_formats/ = three TikTok firsts for Jan 1-3 2027: quiz_city.py X36 "Name this city" (17.2 s), route.py + drive.py X37 "Can you drive from Edmonton to Iqaluit?" (17 s), drop.py X38 "We dropped Edmonton on..." (15.6 s). Inputs in each header; music beat.py with D = length, mixed at 0.6 with fx.wav at 0.7 where there is one, loudnorm -14 LUFS.
empty_land/ = X41 "Sink all the land where almost nobody lives" (YouTube, 16.8 s) and X41T, its Alberta cut (EDM=1). Run grid.py, prep.py, then `anim.py full out.mp4` in a folder with k6.gpkg (Kontur population 2023-11-01, r6 hexagons), ne10/ a1/ lk10/ (Natural Earth 1:10m countries, provinces, lakes), bm.jpg (NASA Blue Marble 5400x2700) and ov.ttf (Overpass variable). Needs ~5 GB of memory with 2 workers. beat.py for sound, loudnorm -14 LUFS.
CITY=tokyo globe.py = X42 "What's straight east of Tokyo?" (TikTok, 16 s), asked for in X31's comments. To add a city: its coordinates, LONS, KEY, SHOW and a NOTE. Same audio as X31: beat.py D=16 at 0.6 + fx_globe.wav at 0.7, loudnorm -14 LUFS.
CUT=yt globe.py = X43, YouTube cut of X31 (13.6 s): moves from the first frame, first landing at ~2.5 s, Edmonton labelled. Audio: beat.py D=13.6 at 0.6 + fx_globe.wav at 0.7, loudnorm -14 LUFS. SR_50M.tif: https://naciscdn.org/naturalearth/50m/raster/SR_50M.zip.
36-flag_globe/flag_globe_red.py = X44 "Your country vanishes if its flag has RED" (YouTube, 15 s), follow-up to X34. Same inputs; copy the script next to cls.json. Audio: beat.py D=15 at 0.6 + fx_globe.wav at 0.8, loudnorm -15 LUFS, limiter at 0.75.
north/ = X45 "How many people live north of Edmonton?" (TikTok, 14.6 s) and X45Y, its YouTube cut (CUT=yt). Globe engine from globe.py; run pop.py first (needs k6.gpkg, Kontur r6, as in empty_land), then north.py next to SR_50M.tif. Another city: LAT, LON0, the CALL lines and the 162/2%/98%/7.9 texts, all from pop.py and a by-country sum. Audio: beat.py D=14.6 at 0.6 + fx_north.wav at 0.7, loudnorm -14 LUFS.
stack3d/provinces/ = X46 "Which province has the most lakes?" (TikTok, 15 s), follow-up to X39. In a folder with p.zip (HydroLAKES points), bm.jpg, SR_50M.tif, ne_10m admin_0, admin_1 and lakes, ov800.ttf (Overpass ExtraBold), and empty f/ and p/: lk.py (counts), ptex.py (textures), `pscene.py track 62 8`, `pscene.py full 62 8` (450 frames, about 50 min on 2 cores, resumes), pover.py full, beat.py. Needs pip bpy.
