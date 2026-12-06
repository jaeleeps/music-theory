#!/usr/bin/env python3
"""Build the text-only edition of the skill in editions/text-only/.

The plugin directory accepts only Markdown, text, JSON, YAML and images from organizations that
aren't Verified, so the edition leaves out the scripts and the score template. Most of it is the
main skill's own files: this copies them, rewrites the few sentences that name a script or the
template, and leaves the edition's hand-written files (score-input.md, score-page.md) alone.

    python3 tools/build_text_edition.py           # write the edition
    python3 tools/build_text_edition.py --check   # exit 1 if it is out of date or has a refused file type

Run it after changing the main skill. If a sentence it rewrites has changed, it stops and names the
file: update the rewrite here (or the hand-written file) to match.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = ROOT / "skills" / "music-theory"
OUT = ROOT / "editions" / "text-only"
SKILL = OUT / "skills" / "music-theory"
ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ""}
HAND_WRITTEN = {"skills/music-theory/references/score-input.md", "skills/music-theory/references/score-page.md", "README.md"}

# (old, new, count): every old string must occur exactly `count` times in the main file.
REWRITES = {
    "SKILL.md": [
        ("It covers the exact MusicXML route (`scripts/read_musicxml.py`), the transcription procedure for images, and how accurate image reading is.",
         "It covers reading MusicXML, the transcription procedure for images, and how accurate image reading is.", 1),
        ("- [references/theory.md]",
         "- [references/score-page.md](references/score-page.md): how to build the score page, the artifact that draws and plays the examples. Read it before drawing the first example.\n- [references/theory.md]", 1),
        (" `scripts/check_abc.py` adds up the bars for you.",
         " Add up every bar note by note; with code execution, a short script of your own can do it.", 1),
        ("4. Build an HTML artifact from `assets/score.html`. Keep its `<head>`, styles and scripts exactly as they are. Replace `TITLE` and `INTRO`, and use one",
         "4. Build an HTML artifact as described in score-page.md, with one", 1),
        (" or open `assets/score.html` with the example filled in.", ".", 1),
        ("A MusicXML file is read exactly by `scripts/read_musicxml.py`. A PDF or photo must be read from enlarged crops (`scripts/zoom.py`), never from the whole page, and a phone photo of a page at a slant is straightened first (`--corners`): in testing,",
         "A MusicXML file holds the exact notes: read them from the file, never from memory of the piece. A PDF or photo must be read from enlarged views of one system at a time, never from the whole page: in testing,", 1),
    ],
    "references/abc-notation.md": [
        ("the renderer that `assets/score.html` loads", "the renderer the score page loads (score-page.md)", 1),
        ("Inside `assets/score.html` the ABC sits", "On the score page the ABC sits", 1),
        ("For more than a few bars, save the ABC and run `python3 scripts/check_abc.py file.abc`. It lists every bar that doesn't fit, and a tuplet still open at a bar line.",
         "Add them up note by note (with code execution, a short script of your own can do it), and check that no tuplet is still open at a bar line.", 1),
        ("the template's", "the score page's", 1),
        ("the template", "the score page", 3),
    ],
    "references/sources.md": [
        ("abcjs 6.7.1 is the version `assets/score.html` loads.", "abcjs 6.7.1 is the version the score page loads.", 1),
    ],
    "references/mtext.md": [
        ("use `assets/score.html` (read abc-notation.md first)", "draw it on the score page (read abc-notation.md and score-page.md first)", 1),
    ],
}
VERBATIM = ["LICENSE", "references/theory.md", "references/pedagogy.md"]


def expected():
    files = {}
    for name in VERBATIM:
        data = (MAIN / name).read_bytes()
        for word in ("scripts/", "assets/", ".py", "score.html"):
            if word.encode() in data:
                sys.exit(f"{name}: mentions {word!r}. Move it from VERBATIM to REWRITES and rewrite that sentence.")
        files[f"skills/music-theory/{name}"] = data
    for name, rules in REWRITES.items():
        text = (MAIN / name).read_text()
        for old, new, count in rules:
            found = text.count(old)
            if found != count:
                sys.exit(f"{name}: expected {count} of {old[:60]!r}…, found {found}. Update REWRITES in {__file__}.")
            text = text.replace(old, new)
        for word in ("scripts/", "assets/", ".py", "score.html"):
            if word in text:
                sys.exit(f"{name}: still mentions {word!r} after the rewrites. Add a rewrite for it.")
        files[f"skills/music-theory/{name}"] = text.encode()
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
    plugin.update({
        "name": "music-theory-text",
        "displayName": "Music Theory (text edition)",
        "description": plugin["description"] + " Text-only edition: no bundled scripts.",
        "icon": "./.claude-plugin/icon.png",
        "homepage": "https://github.com/jaeleeps/music-theory/tree/main/editions/text-only",
    })
    files[".claude-plugin/plugin.json"] = (json.dumps(plugin, indent=2, ensure_ascii=False) + "\n").encode()
    files[".claude-plugin/icon.png"] = (ROOT / ".claude-plugin" / "icon.png").read_bytes()
    return files


def main():
    check = "--check" in sys.argv
    files = expected()
    problems = []
    for rel, data in files.items():
        path = OUT / rel
        if check:
            if not path.exists() or path.read_bytes() != data:
                problems.append(f"out of date: editions/text-only/{rel}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    present = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()}
    for rel in sorted(present - set(files) - HAND_WRITTEN):
        problems.append(f"not built by this script: editions/text-only/{rel}")
    for rel in sorted(HAND_WRITTEN - present):
        problems.append(f"missing hand-written file: editions/text-only/{rel}")
    for rel in sorted(present):
        if pathlib.Path(rel).suffix.lower() not in ALLOWED:
            problems.append(f"file type the directory refuses: editions/text-only/{rel}")
    for p in problems:
        print(p)
    if problems:
        sys.exit(1)
    print("Text edition is up to date." if check else f"Wrote {len(files)} files to editions/text-only/.")


if __name__ == "__main__":
    main()
