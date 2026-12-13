# ChatGPT Recap

Turn your ChatGPT memories into a short year-in-review video set to music. Rediscover the questions you kept asking, the ideas you explored, and the moments that made the year yours.

## Layout

The skill package lives in the [`chatgpt-recap/`](chatgpt-recap) directory:

- `SKILL.md` — skill instructions and workflow
- `agents/openai.yaml` — agent manifest and display metadata
- `assets/example.json` — fictional structural reference for the nine chapters
- `assets/icon.svg` — skill icon
- `scripts/` — renderer, score, film and shader source

## Requirements

Rendering runs on Linux with Python 3.10+, Pycairo, NumPy, SciPy, g++ with C++17, Fontconfig and FFmpeg (libx264, AAC, ffprobe), plus DM Sans / Liberation Sans and Noto Sans CJK SC for Chinese.

See [`chatgpt-recap/SKILL.md`](chatgpt-recap/SKILL.md) for the full workflow and commands.
