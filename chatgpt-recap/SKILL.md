---
name: chatgpt-recap
description: Turn your ChatGPT memories into a short year-in-review video set to music. Rediscover the questions you kept asking, the ideas you explored, and the moments that made the year yours.
---

# ChatGPT Recap

Create a personal annual recap when the user asks for a video about their year with an AI assistant (ChatGPT, Claude, Gemini, 豆包, Kimi, DeepSeek, etc.). Use the year they name, or the current year by default. Respond in their language. Render in Chinese or English to match the request. For other languages, ask which of the two they prefer.

## Find the story

1. Use relevant memories and chat context already available to GPT about the current requester. Use explicit corrections first. Separate events known to fall within the year from recurring interests with uncertain dates. Do not access external accounts, photos, email, other people's data or unrelated documents.
2. If there is enough context, proceed without a form or approval round. If memory is unavailable or too sparse, ask once for three to five highlights, interests or moments. Never substitute the fictional sample, invent events or claim access to the user's full history.
3. Select a distinctive theme grounded in concrete details. Write in the second person with warmth and wit. If the user requested review first, present the theme and copy before rendering.
4. Treat the video as shareable by default. Use YOU or 你 for the cover unless the user explicitly requests a public name. Exclude identifying details, private locations, health, finances, employer information, secrets and sensitive third-party material. Keep only the finished, de-identified copy in a temporary story file outside the skill. Never write raw memories into the package, examples, logs or public files.
5. Distinguish interpretation from measured facts. Use direct quotes only if verifiable and safe. Otherwise use unquoted paraphrases. Avoid fabricated rankings, percentages, time totals or personality test scores.

## Compose nine chapters

Use the keys and array lengths in `assets/example.json` as a structural reference. The example is a fictional gardener. Replace every narrative field with new copy and never mix sample details into a personal report. GPT prepares the JSON internally. Never require the user to write JSON.

Set `brand` to the assistant the viewer actually used and `mark` to the matching preset. ChatGPT is the default and the fallback: `brand` `ChatGPT` with `mark` `knot` (or `chatgpt`) keeps the original six-stroke knot. For other assistants, swap the brand elements — `brand` `Claude` with `mark` `claude` (sunburst pinwheel), `Gemini` with `gemini` (four-point sparkle), `豆包` with `doubao` (rounded sprout blob), `Kimi` with `kimi` (crescent moon), `DeepSeek` with `deepseek` (ascending fin). Use `spark` for a neutral star when the brand is unknown or mixed, or `flower` for the alternate knot style. `assets/example.json` is the ChatGPT default; `assets/example-chatgpt.json` is the same ChatGPT-branded variant. Set `year` to the four-digit reporting year as a string. Split the theme into four short kinetic lines. End with two lines in one upright sans serif. Keep the title within seven characters. Use short, printable lines without emoji.

| Chapter | Story fields | Writing direction |
| --- | --- | --- |
| 01 Keywords | keywords | Sequence nine concise words from a concrete detail to the theme. |
| 02 Roles | features | Show five facets of the person. For each use a two-part heading, a label and one short example. |
| 03 Questions | questions | Write four topic labels, each followed by a question split across three lines. |
| 04 Taste | mix, statement | List seven preferences, then write four lines on what ties them together. |
| 05 Refrains | refrains, aside | Give six characteristic expressions and a three-line callback. |
| 06 Hidden talent | transformation | Show a starting point, an outcome and the ability that connects them. |
| 07 Archetype | identity | Write a three-line creative title, two-line description and three grounded observations. Treat the label as an editorial impression. |
| 08 Through my eyes | reflection | Build two three-line observations and a two-line conclusion from GPT's perspective. |
| 09 Looking ahead | next | Write three specific wishes. The renderer advances the year automatically. |

When a theme has few examples, explore several angles of one supported moment. Ask for missing facts if a chapter would otherwise require invention.

## Render and review

Keep the 42-bar original score, oversized staggered type, shifting gradients, grain and morphing six-stroke knot. Synchronize changes of shape and focus to musical cues. Keep the camera steady. Use the ChatGPT motif without implying official endorsement.

Run from the skill directory on Linux with Python 3.10+, Pycairo, NumPy, SciPy, g++ with C++17, Fontconfig and FFmpeg with libx264, AAC and ffprobe. Use DM Sans or Liberation Sans and install Noto Sans CJK SC for Chinese. On Debian or Ubuntu the system packages are `python3-cairo python3-numpy python3-scipy g++ ffmpeg fontconfig fonts-liberation2 fonts-noto-cjk`.

Use the prepared story path and unused output names. Run the example only for a requested demo or a smoke test.

The renderer checks a 6-digit license code before building. Supply it with `--license CODE` or by exporting `RECAP_LICENSE=CODE`; a missing or invalid code aborts before rendering.

```sh
/usr/bin/python3 scripts/render.py /path/to/story.json --preview /path/to/proof.png
/usr/bin/python3 scripts/render.py /path/to/story.json --output /path/to/recap.mp4 --jobs 3
```

Inspect the 25-frame proof. Check fonts, line lengths, punctuation, correct dates and safe content. Rewrite crowded lines before export. The renderer builds the shader and synthesizes stereo music locally. It checks for 2,352 frames at 1080 by 1920 and 78.4 seconds of matching audio. Verify the final MP4 and deliver it with a brief note about the theme. Do not publish or share it externally without a separate request.
