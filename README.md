# ChatGPT Recap

Turn your memories with any AI assistant into a short year-in-review video set to music. Rediscover the questions you kept asking, the ideas you explored, and the moments that made the year yours.

## Usage

Paste one sentence into your AI assistant to generate a year-in-review video. No install required:

> 根据你对我的记忆，生成一份年度回顾视频

To specify a year:

> 根据你对我的记忆，生成我 2026 年的年度回顾视频。

Rendering requires the 6-digit license code issued by the seller. Pass it with `--license CODE` or set the `RECAP_LICENSE` environment variable; the renderer aborts if the code is missing or invalid.

## Layout

The skill package lives in the [`chatgpt-recap/`](chatgpt-recap) directory:

- `SKILL.md` — skill instructions and workflow
- `agents/openai.yaml` — agent manifest and display metadata
- `assets/example.json` — fictional structural reference for the nine chapters (ChatGPT default)
- `assets/example-chatgpt.json` — ChatGPT-branded variant
- `assets/icon.svg` — skill icon
- `scripts/` — renderer, score, film and shader source

The corner brand mark and label adapt to the assistant. ChatGPT is the default and the fallback (six-stroke knot). For other assistants the brand elements swap: `Claude` (sunburst pinwheel), `Gemini` (four-point sparkle), `豆包` (sprout blob), `Kimi` (crescent moon), `DeepSeek` (ascending fin). Set `brand` and `mark` accordingly; `spark` is a neutral star and `flower` an alternate knot style.

## Examples

Sample proof frame grid (nine chapters):

![Example recap proof](examples/example-recap-proof.png)

The matching sample recap video (1080×1920, 78.4s) is attached to the latest [Release](https://github.com/harveysun93/chatgpt-recap/releases) as `HUI-2026-Chroma-EN.mp4`.

## Requirements

Rendering runs on Linux with Python 3.10+, Pycairo, NumPy, SciPy, g++ with C++17, Fontconfig and FFmpeg (libx264, AAC, ffprobe), plus DM Sans / Liberation Sans and Noto Sans CJK SC for Chinese.

See [`chatgpt-recap/SKILL.md`](chatgpt-recap/SKILL.md) for the full workflow and commands.
