# Opis Nanaman
Voices, animates and posts a Taglish office cartoon. Nothing runs on your PC.

## Posting
Our own poster (`engine/post.py`, workflow **Post**) puts one finished episode a day on YouTube, Facebook and Instagram. TikTok goes through Buffer, because TikTok allows public posts only from approved companies.
- Connecting the channels: [docs/posting-setup.md](docs/posting-setup.md)
- Each platform has its own queue and starts at episode 1, also when it is connected later. `posted.json` remembers what went where.
- Length: aim for 72-85 seconds, never over 89, because Facebook Reels stop at 90 (YouTube Shorts allow 3 minutes, Instagram 15). The end card shortens itself by up to 1.6 s, and the video check flags anything longer.
- The plan is in `cast.json`: 6 episodes on launch day (every two hours from 8 AM), then one a day at 8 AM Manila, when people reach the office. Late runs catch up.
- Episodes from 008 on have two cuts: the full one, and a 40-55 second one for YouTube (`NNN.short.mp4`) without the scenes and lines marked `"long": true`. `"hold": true` in an episode keeps it from being posted.
- Every post carries the platform's own AI label, besides the line in the caption.
- To stop: set `"live"` to `false` in `cast.json`.

## Good to know
- On the first run each character gets a Filipino voice, from Google's library or designed for them, saved in `cast.json` and kept. Google deletes designed voices after a year, so renew them before then.
- Nothing is ever posted while `"live"` is `false`.
- Faces are in `engine/act.py`, side and back views in `engine/views.py`, the 3D office in `engine/world.py`, camera and editing in `engine/render.py`.
- Every episode is one workplace annoyance from `topics.json`. Add your own there.
- `voices/` holds approved recordings, so they are never made again. Fonts are open-licensed (OFL).
- The repository is public. Never put real client or project details in it.

## Making new episodes (the short way)
1. Put the scripts in `episodes/`, list their numbers in `preview/request.txt`, push.
2. GitHub checks the scripts, records the missing voices (5 lines per request), listens to every line, makes bad ones again, renders all episodes at once and checks each video.
3. If the daily voice limit is reached, it continues by itself at about 4:12 PM Manila time.
4. Read `REPORT.md` on the `preview` branch: it lists only what a person should still listen to. The videos and one overview picture per episode are next to it.
5. To record a line again, put its file name in `preview/retake.txt` and push a change to `preview/request.txt`.
- `python run.py join week1 001 002 003 004 005` makes one long video from finished ones in `out/`.
