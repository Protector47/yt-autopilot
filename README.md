# yt-autopilot

![yt-autopilot banner](assets/banner.svg)

[![CI](https://github.com/Protector47/yt-autopilot/actions/workflows/ci.yml/badge.svg)](https://github.com/Protector47/yt-autopilot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

Open source, bring your own keys YouTube automation toolkit. It takes a topic
and walks it through the whole pipeline: hook and script writing, SEO metadata,
a thumbnail, a narrated video assembled into a real MP4 with subtitles, and an
upload to YouTube with scheduling. Every network step is optional. With no API
keys at all, the toolkit still produces a complete script, SEO pack, thumbnail,
and a playable video offline.

## The problem

Publishing consistently on YouTube means repeating the same chain of tasks for
every video: write a hook, draft a script that holds attention, write a title
and description, pick tags, make a thumbnail, record or assemble the video, add
captions, then upload and schedule. Most tools solve one slice and lock you into
their account and their billing. yt-autopilot does the whole chain locally, uses
your own provider keys, and never asks you to hand over your channel.

## What it will not do

This toolkit has no bulk fake engagement, no view or subscriber inflation, and
nothing that works around the YouTube API Terms of Service. Uploads are private
by default and nothing is published publicly unless you explicitly ask for it.
You stay responsible for the content you publish under your own account.

## Architecture

```mermaid
flowchart TD
    A[Topic or YAML config] --> B[Script writer]
    B --> C[SEO writer]
    B --> D[Thumbnail builder]
    B --> E[Video assembler]
    E --> F[TTS provider]
    E --> G[Slides with Pillow]
    E --> H[ffmpeg mux plus SRT]
    C --> I[Upload stage]
    D --> I
    H --> I
    I --> J[YouTube Data API v3]

    subgraph LLM providers
      B -. pluggable .-> K[Anthropic]
      B -. pluggable .-> L[OpenAI compatible]
      B -. pluggable .-> M[Ollama]
      B -. fallback .-> N[Offline deterministic]
    end
```

Each stage writes its output into one folder per video and records progress in
`state.json`, so a long run can resume after an interruption.

## Install

Requires Python 3.10 or newer and ffmpeg on your PATH.

Install ffmpeg:

- Debian or Ubuntu: `sudo apt-get install -y ffmpeg`
- macOS with Homebrew: `brew install ffmpeg`
- Windows with winget: `winget install Gyan.FFmpeg`

Install the toolkit:

```bash
pip install yt-autopilot
```

Optional extras:

```bash
pip install "yt-autopilot[youtube]"   # Google API client for uploads
pip install "yt-autopilot[tts]"       # gTTS and pyttsx3 for speech
```

From source:

```bash
git clone https://github.com/Protector47/yt-autopilot.git
cd yt-autopilot
pip install -e ".[dev]"
pytest
```

## Provider keys

Keys are read from the environment. None are required for offline use.

| Variable | Used by |
| --- | --- |
| `ANTHROPIC_API_KEY` | Claude script and SEO writing |
| `OPENAI_API_KEY` | OpenAI chat, images, and TTS |
| `OPENAI_BASE_URL` | Any OpenAI compatible endpoint |
| `OLLAMA_HOST` | Local Ollama server |
| `ELEVENLABS_API_KEY` | ElevenLabs TTS |

## Google Cloud OAuth setup

Uploading uses your own OAuth client so videos land on your channel.

1. Open the [Google Cloud Console](https://console.cloud.google.com/) and create
   or select a project.
2. Under APIs and Services, enable the YouTube Data API v3.
3. Open the OAuth consent screen, choose External, and add yourself as a test
   user. Keep the app in testing mode for personal use.
4. Under Credentials, create an OAuth client ID of type Desktop app.
5. Download the client secret JSON and save it next to your config as
   `client_secret.json`.
6. The first publish run opens a browser to authorize the app and then caches a
   `token.json` for later runs.

Both `client_secret*.json` and token files are listed in `.gitignore`. Never
commit them.

## Usage

Every command prints JSON to stdout. Run `yt-autopilot --help` for the full list.

### Script

```bash
yt-autopilot script --topic "How DNS Works" --niche networking \
  --audience beginner --body-points 4 --llm auto --out script.json
```

It returns hook variants with named strategies, an outline, and full narration
with retention beats per section.

### SEO

```bash
yt-autopilot seo --topic "How DNS Works" --script script.json \
  --tag dns --tag networking --out seo.json
```

Titles, a description, tags, chapters derived from the script timing, and
hashtags.

### Thumbnail

```bash
yt-autopilot thumbnail --topic "How DNS Works" --tone bold --out-dir outputs
```

Writes thumbnail text, an image prompt, and a rendered `thumbnail.png`. Add
`--ai-background` to generate the background with the OpenAI images API.

### Video

```bash
yt-autopilot video --script script.json --tts offline \
  --out-dir outputs --burn-subtitles
```

Synthesizes narration, renders a slide per section, and muxes a real MP4 with an
SRT sidecar. The offline TTS uses pyttsx3 when it is installed and otherwise
writes a correctly timed narration track so the video is always playable.

### Upload

```bash
# Dry run by default: prints exactly what would be sent, uploads nothing.
yt-autopilot upload --video outputs/video.mp4 --title "How DNS Works" \
  --description "A clear guide." --tag dns --privacy private

# Actually upload and schedule for a future time.
yt-autopilot upload --video outputs/video.mp4 --title "How DNS Works" \
  --privacy private --publish-at 2026-12-25T10:00:00Z \
  --thumbnail outputs/thumbnail.png --publish
```

Scheduling with `--publish-at` requires `--privacy private`; YouTube flips it to
public at the scheduled time.

### Full pipeline

```bash
yt-autopilot pipeline --config examples/pipeline.yaml
```

This runs script, SEO, thumbnail, video, and a dry run upload from one YAML
file. Rerun to resume; finished stages are skipped unless you pass `--force`.
Stop early with `--until video`. Publish for real by setting `publish: true` in
the config or passing `--publish`.

See [examples/pipeline.yaml](examples/pipeline.yaml) for every option and
[examples/topic.yaml](examples/topic.yaml) for a minimal config.

## Cost and quotas

- LLM, cloud TTS, and image generation bill to your provider account by usage.
  The offline provider and offline TTS cost nothing and need no network.
- The YouTube Data API has a default quota of 10000 units per day. A video
  upload costs about 1600 units, so the default quota allows roughly six uploads
  per day. Setting a thumbnail costs about 50 units. Request more quota from the
  Google Cloud Console if you need it.
- Keep uploads private or unlisted while you test to avoid publishing drafts.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
python scripts/check_dashes.py
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports go to
[SECURITY.md](SECURITY.md).

## License

MIT. See [LICENSE](LICENSE).

---

Maintained by [Protector47](https://github.com/Protector47) · https://www.protector47.com/
