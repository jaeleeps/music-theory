# music-theory

[![Latest release](https://img.shields.io/github/v/release/jaeleeps/music-theory)](https://github.com/jaeleeps/music-theory/releases/latest)
[![License: MIT](https://img.shields.io/github/license/jaeleeps/music-theory)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-agentskills.io-blue)](https://agentskills.io)

![music-theory icon](.claude-plugin/icon.png)

An [Agent Skill](https://agentskills.io) that works as a study partner for **music theory, analysis, and piano pedagogy** at university and conservatory level, and **draws musical examples on real staves** that you can play back.

- **Theory and analysis**: harmony, Roman numerals and figured bass, voice leading, counterpoint, form. It checks part-writing against a full checklist and reports each problem by bar, beat, and voice.
- **Staff notation**: examples are written in [ABC notation](https://abcnotation.com) and drawn with [abcjs](https://github.com/paulrosen/abcjs): grand staff, SATB on two staves, Roman numerals, figured bass, fingering, dynamics, and a Play button.
- **Practice**: quizzes one question at a time, ear training with hidden answers, and returning to the topics you missed.
- **Reading your scores**: MusicXML files (`.musicxml`, `.mxl`) are read exactly, with a standard-library script. PDFs and photos are cut into enlarged crops, read visually, and transcribed for you to confirm. Phone photos of a page at a slant or in uneven light are straightened and evened out first. `.mtext` plain-text scores are read directly. See [the score-reading test](docs/score-reading-test.md) for how accurate that is.
- **Pedagogy**: method comparisons, learning theory, lesson plans, practice strategies, repertoire levels, and help with graduate written work. It never invents citations.

## See it in action

Ask for an example, and Claude draws it on a staff in a side panel that you can play back:

![claude.ai chat asking the skill to draw Happy Birthday. The artifact panel shows the melody on a treble staff in C major, 3/4, with lyrics under the notes, a Play button, and the pitches spelled out in text below the staff.](docs/images/claude-ai-demo.png)

Harmony examples use the same panel. Here, a four-part chorale with Roman numerals and figured bass:

![Example: a four-part chorale in B♭ with Roman numerals, and figured bass](assets/example.png)

## Install

**claude.ai (web, desktop, mobile)**: no terminal needed.
1. Turn on **Code execution and file creation** in [Settings → Capabilities](https://claude.ai/settings/capabilities).
2. Download `music-theory.zip` from the [latest release](https://github.com/jaeleeps/music-theory/releases/latest).
3. In [Customize → Skills](https://claude.ai/customize/skills), click **+** → **+ Create skill** → **Upload a skill**, choose the zip, and turn the skill on.

![claude.ai Upload a skill dialog, with a drop zone for the skill file and a security scan that runs on upload](docs/images/claude-ai-upload.png)

![The music-theory skill installed in claude.ai, with its SKILL.md, references, scripts, and assets listed](docs/images/claude-ai-installed.png)

See the [claude.ai guide](docs/claude-ai.md) for Team and Enterprise plans, example prompts, building the zip yourself, updating to a new version, and troubleshooting.

**Any agent (Claude Code, Codex, Gemini CLI, Cursor, GitHub Copilot, OpenCode, …)**, using the [`skills`](https://github.com/vercel-labs/skills) installer:

```bash
npx skills add jaeleeps/music-theory
npx skills add jaeleeps/music-theory -g     # every project (user scope)
```

**Claude Code plugin:**

```
/plugin marketplace add jaeleeps/music-theory
/plugin install music-theory@music-theory
```

**Text edition**: `editions/text-only/` holds the same skill with no bundled scripts or HTML template (`/plugin install music-theory-text --marketplace jaeleeps/music-theory`). It reads photos and checks bars with code Claude writes on the spot, which is less tested; prefer the full edition above.

## Usage

Ask in plain language, for example:
- *"Explain the Neapolitan sixth and show me how it resolves in C minor."*
- *"Check my part-writing:"* followed by your chorale in text or a photo of it.
- *"Analyze bars 9–16 of this."* with a MusicXML file, an `.mtext` file, a PDF, or a phone photo of the page attached.
- *"Quiz me on seventh-chord inversions, one at a time."*
- *"Compare the reading approaches of Faber Piano Adventures and The Music Tree."*

In claude.ai, examples appear as an artifact with the staves and a Play button. A red warning box under a staff means the notation has an error, so tell Claude and it will fix it.

**Sending a score.** MusicXML and `.mtext` files are read exactly. For a PDF or a photo, Claude straightens the page (a phone shot at a slant is fine), reads enlarged crops, and shows its transcription on a staff for you to confirm before analyzing. It marks notes it isn't sure of instead of guessing them. See [Send a score](docs/claude-ai.md#5-send-a-score) for photo tips and what to expect.

## What it runs and accesses

- **Instructions and references**: Markdown files that Claude reads (`SKILL.md`, `references/`).
- **Score pages**: when Claude draws an example, it builds an HTML artifact from `assets/score.html`. In your browser, that page loads the open-source abcjs library from `cdnjs.cloudflare.com` to draw the notation, and plays sound with your browser's built-in Web Audio. It sends nothing you type anywhere.
- **Three helper scripts**, which Claude runs only on a file you give it or one it wrote, in its code-execution sandbox:
  - `scripts/read_musicxml.py` reads a MusicXML file and prints its notes as text. It uses only Python's standard library.
  - `scripts/zoom.py` saves enlarged crops of a score image, after optionally straightening the page, cutting away a book's facing page and flattening its curled staff lines (`scripts/book.py`), and evening out the light. It uses Pillow, and numpy when present (`--book` needs it).
  - `scripts/check_abc.py` adds up every bar of an ABC transcription and lists the bars that don't fit the meter. It uses only Python's standard library.

  None of the scripts makes network requests or changes any file except the crops and cleaned page `zoom.py` writes.
- **No hooks, MCP servers, telemetry, or data collection.** See [PRIVACY.md](PRIVACY.md).

The `evals/` test suite isn't part of normal use. It runs only when a maintainer starts it by hand.

## Layout

- `skills/music-theory/`: the skill. Installers copy only this folder.
  - `SKILL.md`: the workflow for teaching, checking, quizzing, and drawing staves.
  - `references/abc-notation.md`: ABC syntax as abcjs renders it, the octave rules, grand staff and SATB layout, and a pre-render checklist.
  - `references/theory.md`: labeling conventions, part-writing and counterpoint checklists, and the analysis procedure.
  - `references/pedagogy.md`: piano pedagogy methods, learning theory, lesson planning, practice, and leveling.
  - `references/sources.md`: vetted real references (open textbooks, notation guides, pedagogy, scores), so the skill never invents citations.
  - `assets/score.html`: the page template that draws and plays the examples.
  - `scripts/read_musicxml.py`: prints the notes of a MusicXML score as text (standard library only).
  - `scripts/zoom.py`: straightens and evens out a score photo, then cuts it into enlarged crops for reading (Pillow).
  - `scripts/book.py`: used by `zoom.py --book`: cuts a book photo at the fold and straightens lines curled by the spine (numpy; a port of music-web's photo preparation).
  - `scripts/check_abc.py`: lists the bars of an ABC tune that don't add up to the meter (standard library only).
  - `references/score-input.md`: how to read scores the student sends (MusicXML, `.mtext`, PDF, photo), including the transcription procedure.
  - `references/mtext.md`: the `.mtext` plain-text score format, and how to draw it as ABC.
- `.claude-plugin/`: the Claude Code plugin and marketplace manifests.
- `docs/score-reading-test.md` and `evals/score-reading/`: the blind test of reading notation from images, with its scripts, images, answer key, and results.
- `docs/claude-ai.md`: a step-by-step guide to using the skill in claude.ai.
- `editions/text-only/`: the [text edition](editions/text-only/README.md), a second plugin (`music-theory-text`) with the same guidance as Markdown only, for directories that refuse scripts. Built from the main skill by `tools/build_text_edition.py`; run it after changing the skill (`--check` reports drift).
- `.github/workflows/release.yml`: builds `music-theory.zip` and attaches it to each GitHub release. Each release also carries the same file as `music-theory.skill` (claude.ai's **Upload new version** accepts only that name), uploaded by hand for now.
- `assets/`: the icon (PNG for listings, SVG source) and the README example image.
- `docs/images/`: claude.ai screenshots used in the README and the guide.
- `PRIVACY.md`: privacy policy.

## Renderer

The notation format (ABC) and the renderer (abcjs, loaded in `assets/score.html`) are kept separate, so the renderer can be replaced without rewriting the skill. abcjs 6.7.1 cannot draw a few symbols: pedal marks, ottava lines, *fp*, inverted turns, two-note tremolos, simile signs, and dotted barlines. Some of these fail without any warning. `references/abc-notation.md` lists each one and the text workaround the skill uses instead.

## License

[MIT](LICENSE)
