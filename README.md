# Shorts Factory

Production line for Roblox-style animated shorts: idea -> script -> voice -> audio mix ->
job card for the animator -> (the animator animates) -> final assembly with captions -> checks.

## 1. Setup (once)

1. Install **Python 3.11+** and **ffmpeg 6+** (Windows: `winget install Gyan.FFmpeg`; Mac: `brew install ffmpeg`; Linux: `apt install ffmpeg`).
2. In the project folder:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Windows)   |   source .venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   ```
3. Check that everything works, without any API key:
   ```
   python run.py selftest
   ```
   It must print `SELFTEST PASSED`. The test output is in `projects/...-mock/`.
4. Copy `.env.example` to `.env` and fill in the keys: `ANTHROPIC_API_KEY` (platform.claude.com) and `ELEVENLABS_API_KEY` (elevenlabs.io -> Developers -> API keys).
5. Pick the voice: `python run.py voices`, then copy the `voice_id` into `config.yaml`.
6. Generate the sound effects and the music: `python run.py sfx-pack` and `python run.py music-pack`
   (or put your own licensed music in `assets/music/<mood>/`).
7. Edit `config.yaml`: the channel name and the **library** (the sets and characters you actually have).

## 2. Daily workflow

| Step | Command | What you get |
| --- | --- | --- |
| Ideas | `python run.py ideas --n 15` | `projects/ideas_*.json`, a scored list in the terminal |
| Script | `python run.py new --ideas projects/ideas_X.json --pick 3 --script-only` | `projects/<slug>/script.md` to read |
| (optional) edit | change `script.json` by hand | - |
| Pre-production | `python run.py prep <slug>` | `master.wav`, `animatic.mp4`, `shot_prompts.html` |
| Images + clips | the prompts in `shot_prompts.html` (AI Studio / Kling) | `keyframes/shot_XX.png`, `clips/shot_XX.mp4` |
| Animation | `python run.py assemble <slug>` | `render.mp4`, cut exactly to the shots |
| Final | `python run.py final <slug>` | `final.mp4`, `qa_report.json`, `upload.txt` |

Without `--script-only`, `new` goes straight on to pre-production as well.
You can also start from a premise you wrote yourself: `python run.py new --premise "A boy discovers ..."`.

## 3. What each project file is

- `script.json` / `script.md`: the final script (narration in beats + a shot for each beat + title/description).
- `script_v0.json`, `critic_1.json`: the first draft and the critique (so you can see what changed).
- `voice.*`, `alignment.json`, `words.json`: the voice and the exact timing of every word.
- `master.wav`: voice + music + effects, normalised to -14 LUFS (the same level measured on the reference channel).
- `captions.json` / `captions.ass`: the captions (2-5 words, the key word in red).
- `animatic.mp4`: reference video with every shot described on screen, over the final audio.
- `job_card.md`, `shots.csv`: the job card for the animator.
- `final.mp4`: the video to upload. `qa_report.json`: the checks. `upload.txt`: title, description, pinned comment.

## 4. Useful settings (config.yaml)

- Voice pace: `voice.settings.speed` (max 1.2) and `voice.tempo` (extra speed-up). Target: ~3.5 words/s; `prep` prints the value it got.
- Story length: `story.min_words` / `max_words`.
- Captions: `captions.*` (font, size, position, colours).
- Zoom on key words: `video.punch_in`.
- Script quality: `llm.model` (`claude-opus-5-5` for maximum quality) and `llm.critic_rounds`.

## 5. Common problems

- `Missing ANTHROPIC_API_KEY`: you haven't created `.env`, or the key is wrong.
- `Can't find 'ffmpeg'`: ffmpeg isn't installed or isn't on the PATH.
- The script fails validation: open `script.json`, fix what the terminal reports, run `prep` again.
- The delivered animation has a different resolution/fps: it is adapted automatically; QA warns you if it is too short.
