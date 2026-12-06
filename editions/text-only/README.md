# music-theory, text edition

The same study partner as the [full music-theory skill](../../README.md), as Markdown only: the theory, pedagogy, ABC notation and score-reading guidance are identical, but there are no bundled scripts or HTML template, so it fits directories that accept only text files.

What changes without the scripts:

- **Staves:** Claude writes the score page (abcjs, with a Play button) itself from a description, instead of filling in a tested template.
- **MusicXML and photos:** Claude parses the file or crops and straightens the photo with code it writes on the spot, when code execution is on. Without code execution, it reads the XML as text and asks for close-up photos. The full edition's scripts were tested for accuracy; this edition's on-the-spot code wasn't.
- **Bar checks:** done by adding up the notes, not by the bundled checker.

Install in Claude Code:

```
/plugin install music-theory-text --marketplace jaeleeps/music-theory
```

For the most reliable photo reading, install the full edition from the [releases](https://github.com/jaeleeps/music-theory/releases/latest) instead.

This folder is built from the main skill by `tools/build_text_edition.py`; only `README.md`, `references/score-input.md` and `references/score-page.md` are written by hand. Don't edit the other files here: change the main skill and run the script.
