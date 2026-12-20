# Daily Shorts Automation

Fully automatic pipeline: 3 short motivational videos a day, posted to a
Facebook Page and a YouTube channel, with a daily Telegram report — runs
entirely on **GitHub Actions' free tier**. No Claude session, no paid
server, no manual approval needed once it's set up.

## What it does, each run

1. Picks the day's idea from `content/ideas.json` (rotates automatically,
   no duplicate within the same day).
2. Downloads 3 free, legal, royalty-free photos from
   [Pixabay](https://pixabay.com/api/docs/) matching the idea's mood, and
   builds an image slideshow out of them (slow Ken Burns zoom on each,
   crossfade between them) — no video footage needed.
3. Generates an English voice-over with **Piper** — a free, open-source
   neural TTS engine (not tied to any single company's browser/OS; it's
   just a Python package + a small voice-model file, so it runs the same
   on GitHub Actions, Linux, Windows or Mac).
4. Picks a royalty-free music track you've added to `content/music/`.
5. Burns in big, bold, line-by-line captions timed to the voice (the style
   that performed best in the reference reels you shared).
6. Publishes the result as a Facebook Reel and a YouTube Short.
7. Sends you a Telegram message saying what was posted (and a separate
   daily message with total views/subscribers).

## One-time setup (about 30–45 minutes total)

### 1. Create the repo
Create a new **private** GitHub repository and push all these files to it.

### 2. Facebook Page access token
1. Create the new Facebook Page for this channel (if not already created).
2. Go to [Meta for Developers](https://developers.facebook.com/) → create
   an App → add the "Facebook Login" + Pages product.
3. Use the Graph API Explorer to generate a User access token with
   `pages_show_list, pages_manage_posts, pages_read_engagement` permissions,
   then exchange it for a long-lived token, then fetch your Page's
   long-lived Page Access Token (Meta's docs: "Page Access Tokens").
4. Add GitHub repo secrets:
   - `FB_PAGE_ID` — your new Page's numeric ID
   - `FB_PAGE_ACCESS_TOKEN` — the long-lived Page token

### 3. YouTube API access
1. Create the new YouTube channel (if not already created).
2. Go to [Google Cloud Console](https://console.cloud.google.com/) →
   new project → enable **YouTube Data API v3**.
3. Create OAuth 2.0 Client ID credentials, type **Desktop app**, download
   the JSON.
4. On your own computer: `pip install google-auth-oauthlib` then
   `python scripts/get_youtube_refresh_token.py path/to/client_secret.json`
   — sign in with the Google account that owns the channel, approve, and
   copy the three values it prints.
5. Add GitHub repo secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`,
   `YT_REFRESH_TOKEN`. Also add `YT_CHANNEL_ID` (from YouTube Studio →
   Settings → Channel → Advanced).

### 4. Pixabay (free photos)
Log in free at https://pixabay.com/api/docs/ (Google/Facebook login works) and add
the key as secret `PIXABAY_API_KEY`. (We switched from Pexels because Pexels
paused issuing new API keys in Dec 2026 — "New API key issuance is currently
paused and cannot be requested".) This uses Pixabay's Images API to pull
3 royalty-free images per video.

### 5. Telegram daily messages
1. In Telegram, message **@BotFather** → `/newbot` → follow the prompts →
   copy the bot token.
2. Send your new bot any message, then open in a browser:
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` and copy the
   `"chat":{"id": ...}` number.
3. Add GitHub repo secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.

### 6. Background music
Download 4–5 free instrumental tracks (YouTube Audio Library, Pixabay
Music, or Mixkit — all free for this use) and commit them as `.mp3` files
into `content/music/`.

### 7. Repo variable
In repo Settings → Secrets and variables → Actions → Variables tab, add
`BRAND_TEXT` = `MOTIfy` (or whatever you rename the channel to) — the small
watermark text shown top-left of every video.

### 8. Turn it on
Go to the Actions tab, enable workflows, and optionally run
**Daily Shorts Automation** once manually ("Run workflow") to confirm
everything works before leaving it on the schedule.

## How "good motivations" get found (and why it's not fully hands-off)

`content/ideas.json` starts with 10 hand-curated ideas written to match the
pattern found in your reference reels (surprising twist + personally
relatable, not generic quotes). That alone repeats every ~3 days, so there's
a second piece:

**`scripts/generate_ideas.py`**, run weekly by `.github/workflows/generate_ideas.yml`:
1. Sends Google's **Gemini API** (free tier for text generation — genuinely
   free at this volume, official, unlike video) a prompt that encodes the
   exact winning pattern, and asks for new one-liners in our JSON schema.
2. Filters out anything too similar (by word overlap) to captions already
   used, so it doesn't quietly repeat itself.
3. Writes the batch to `content/ideas_review.json` — **not** straight into
   `ideas.json`. You get a Telegram ping, skim the ~15 candidates (a couple
   of minutes), delete the weak ones, and copy the rest into `ideas.json`
   yourself.

That last step is deliberate, not a limitation to "fix" later: letting an
AI write captions AND judge its own captions AND publish them with zero
human in the loop is exactly how channels end up posting bland, off-brand
content. A 2-minute weekly skim is a small, worthwhile price for actually
good content.

Add `GEMINI_API_KEY` (free at https://aistudio.google.com/apikey) as a
GitHub secret to enable this.

You can also seed ideas manually any time — just follow the same shape:
`id`, `caption_full`, `lines` (for the on-screen captions), `hashtags`,
`visual_keyword` (for the Pixabay photo search).

### Emphasizing punch words (variable caption size)
Wrap a word or phrase in `**double asterisks**` inside a `lines` entry —
e.g. `"wait for the **perfect moment**"` — and it pops in noticeably
bigger (and still animates in) than the rest of that line, the way the
strongest word in a caption stands out in the reference reels. Use it on
1 key word or phrase per line, not every word, or it loses its effect.

## Feeding in a new idea yourself, on demand

Whenever you spot a good idea yourself — a theme ("love failure", "family
life"), a rough thought, or a full quote you found somewhere — you don't
have to wait for the daily rotation or the weekly auto-generation:

1. Go to your repo's **Actions** tab → **"Feed a New Idea (On-Demand)"**
   → **Run workflow**.
2. Paste your idea into the text box (a word, a sentence, anything).
3. Click Run.

It expands your input into a finished caption (via Gemini, matching the
channel's pattern), builds the video, **posts it immediately** to Facebook
and YouTube, sends you the Telegram confirmation, and saves the finished
idea into `content/ideas.json` so it also joins the normal 3x/day rotation
from then on. This runs alongside the scheduled automation — it doesn't
replace or pause it.

## Costs
Everything used here (GitHub Actions minutes for a public/private repo at
this volume, Piper TTS, Pixabay API, Telegram Bot API, Facebook Graph API,
YouTube Data API) is free at this scale, and none of it depends on any one
computer, browser or operating system — it all runs on GitHub's own Linux
servers. If you later want AI-generated video clips instead of stock
footage (like 3 of the 5 reels you shared), swap `fetch_background.py` for
a call to Google's Gemini/Veo API — it has a free quota, and the rest of
the pipeline stays the same.

## Why Piper instead of a browser-based TTS
Some free TTS tricks work by quietly reusing a browser's internal
read-aloud service (e.g. "edge-tts" piggybacks on Microsoft Edge's engine).
That's unofficial, can break without notice, and ties you to one company's
plumbing. **Piper** (https://github.com/OHF-voice/piper1-gpl) is a real
open-source project: MIT/GPL-licensed code with openly published voice
models, maintained independently of any browser, and it runs identically
wherever Python runs — GitHub's Linux runners included. That's why it's
used here instead.
