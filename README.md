# Opis Nanaman
Writes, voices, animates and posts a Taglish SAP office cartoon every Mon, Wed and Fri. Nothing runs on your PC.

## One-time setup
1. **Gemini** (free tier): create an API key in Google AI Studio. It writes the scripts and speaks all the voices.
2. **GitHub**: create a **public** repository and upload everything in this folder, including the hidden `.github` folder.
3. In the repository: Settings > Secrets and variables > Actions. Add `GEMINI_API_KEY`.
4. Actions > New episode > Run workflow. This is a preview: the video lands under the run's Artifacts and nothing is posted.
5. Happy with the voices? Connect YouTube, TikTok and a Facebook Page in **Buffer** (free), add its key as `BUFFER_API_KEY`, set Settings > Pages > Source to **GitHub Actions**, then change `"live": false` to `true` in `cast.json`.

## Good to know
- On the first run each character gets a Filipino voice, from Google's library or designed for them, saved in `cast.json` and kept. Google deletes designed voices after a year, so renew them before then.
- Nothing is ever posted while `"live"` is `false`.
- Faces are in `engine/act.py`, side and back views in `engine/views.py`, the 3D office in `engine/world.py`, camera and editing in `engine/render.py`.
- Every episode is one workplace annoyance from `topics.json`. Add your own there.
- `voices/` holds approved recordings, so they are never made again. Fonts are open-licensed (OFL).
- Episodes 001-003 are ready. From 004 on, scripts are written automatically and `story.json` keeps the continuity.
- Schedule: the `cron` line in `.github/workflows/episode.yml` (UTC). To stop: Actions > New episode > Disable workflow.
- The repository is public. Never put real client or project details in it.
