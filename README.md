# AquaMind - 60 s vertical reel (Runway AI footage + ffmpeg assembly)

Result: 1080x1920 (9:16), 30 fps, exactly 60.0 s. Music = the track from your Humanovators video (first 60 s,
`assets/song_60s.m4a`). Text cards and ending follow the same template as that video: black screen, centred
light sans-serif white text, slow fades, logo reveal on black.

## Timeline
| Time | Content |
|---|---|
| 0:00-0:07 | Scene 1 - dry reservoir, aerial |
| 0:07-0:10.4 | Card: Tunisia is facing growing water scarcity. |
| 0:10.4-0:17.4 | Scene 2 - flood irrigation |
| 0:17.4-0:20.8 | Card: Too much water is lost through inefficient irrigation. |
| 0:20.8-0:27.8 | Scene 3 - leaks / runoff / evaporation (4 s + 3 s) |
| 0:27.8-0:31.2 | Card: Every wasted drop increases pressure on limited resources. |
| 0:31.2-0:38.2 | Scene 4 - farmer inspecting dry soil |
| 0:38.2-0:41.6 | Card: Farmers need better information to make better decisions. |
| 0:41.6-0:48.6 | Scene 5 - sensor / drip / dashboard (3 s + 2 s + 2 s) |
| 0:48.6-0:52 | Card: Precision irrigation can help use water more intelligently. |
| 0:52-1:00 | Pure black -> logo reveal with turquoise glow -> AQUAMIND + tagline |

## Steps
1. The original logo is already in `assets/aquamind_logo.png` (201x165 px - a higher-resolution file will look sharper).
2. `npm install @runwayml/sdk` (Node 18+) and `pip install pillow`; ffmpeg must be in PATH.
3. `export RUNWAYML_API_SECRET=key_xxx`  (never paste the key in code or share it)
4. `node generate_clips.mjs --dry-run`   -> prints the 8 prompts, costs nothing
5. `node generate_clips.mjs`             -> generates 35 s of video. THIS CONSUMES RUNWAY CREDITS.
   Re-run with `--only s4_farmer` to redo one shot (existing clips are skipped, failed tasks are not auto-retried).
6. `python3 assemble.py --logo assets/aquamind_logo.png` -> `AquaMind_reel.mp4`

Test the layout first with no credits: `python3 assemble.py --logo assets/aquamind_logo.png --placeholder`.

## Notes
- Model/ratio/duration are in `shots.json` (gen4.5, 720:1280, 2-10 s integers). Confirm your project has access
  to that model in the Runway developer portal before running; change `model` there if needed.
- Runway outputs 720x1280; assemble.py upscales to 1080x1920.
- AI video cannot write legible text: the dashboard shot asks for an abstract blurred screen. If you want a real
  dashboard, composite a screenshot over that shot in your editor.
- Check that the song has no vocals between 0:00 and 1:00 before publishing, and that you have the rights to it.
- Font: Work Sans (SIL Open Font License, see assets/OFL.txt).
