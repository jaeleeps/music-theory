# Reading a score the student sends

There are two routes, and they differ a lot in reliability:

| The student sends | Route | Reliability |
|---|---|---|
| A MusicXML file (`.musicxml`, `.xml`, `.mxl`) | Read the notes from the file (Route 1). | **Exact.** Every pitch and rhythm comes from the file itself. |
| An `.mtext` file | Read the text directly, following [mtext.md](mtext.md). | **Exact**, like MusicXML. If its metadata says `source: omr`, it came from a scan, so have the student confirm the bars that matter. |
| A PDF, photo, or screenshot of a score | Read enlarged views of one system at a time, using the transcription procedure below. | **Good when zoomed, poor when not.** See "Accuracy" below. Always have the student confirm. |

When a passage is long, dense, or important (graded analysis, a lecture-recital), ask whether they have, or can get, a MusicXML version. Many scores on IMSLP and MuseScore.com have one, and any notation program can export one (Finale, Sibelius, Dorico, MuseScore: **File → Export → MusicXML**). Optical music recognition apps (e.g. Audiveris, which is free, or PlayScore) can also convert a clean PDF to MusicXML. Their output has errors too, but the student can correct it in a notation program before sending it.

A PDF exported from notation software is still only a picture of the music for this purpose. Its text layer holds music-font characters, not notes. Treat it like an image.

## Route 1: MusicXML

MusicXML is plain XML; a `.mxl` file is a zip archive holding it. Uploaded files are wherever the environment puts them (in claude.ai, usually under `/mnt/user-data/uploads/`).

- **With code execution**, parse it with a short script of your own (Python's standard library is enough: `zipfile` for `.mxl`, `xml.etree.ElementTree` for the XML). List clefs, key and meter changes, then each measure's notes by part, staff and voice, with each note's onset and duration in quarter notes (`<duration>` divided by the current `<divisions>`). Remember that `<chord/>` marks a note sounding with the previous one, `<backup>` and `<forward>` move the time position, and `<tie type="start">` joins notes.
- **Without code execution**, read the XML text a few measures at a time, keeping the same track of `<divisions>`, `<chord/>`, `<backup>` and accidentals (`<alter>`).
- For harmonic analysis, list every pitch sounding at each onset, lowest first, including notes held over.
- For a long score, work a section at a time instead of everything at once.
- Use these pitches as they are. Don't "correct" them from memory of the piece. If the file seems to contradict the edition the student is using, say so.

## Route 2: images and PDFs

### Transcription procedure

1. **Orient first.** Before reading any notes, write down: the clef of every staff, the key signature (count the sharps or flats), the meter, the tempo or character marking, the first bar number, whether the first bar is a pickup, and any clef changes, octave clefs, or 8va lines.
2. **Ask which bars matter.** Transcribe only those. Long transcriptions multiply errors.
3. **Zoom before reading notes. Never transcribe from the whole page.** Read enlarged views, one system at a time:
   - **With code execution**, crop and enlarge the image with your own code (for example with Pillow): one strip per system, enlarged so the distance between two staff lines is about 40 px, then tighter crops of dense bars. For a PDF, first turn the page into an image (e.g. `pdftoppm -r 200 -png score.pdf page`, or `pypdfium2` if it is available). Look at each crop with your image-viewing tool.
   - **Phone photos:** if the page is at a slant, straighten it before cropping: estimate the page's four corners and apply a perspective transform. Check the straightened page: the staff lines should run level.
   - **Without code execution**, ask the student for close-up photos of one system at a time.
4. **Work in small chunks**: 2–4 bars at a time, staff by staff. For each note, decide the line or space, then apply the clef, then the key signature, then any accidental earlier in the same bar. Under an 8va or 8vb line, write the notes as they sound (an octave up or down), not as printed.
5. **Count every bar** against the meter. A bar that doesn't add up has a rhythm error. Don't count by eye: add up every note and rest of every voice (with code execution, a short script of your own can do it). Fix each bar that doesn't fit by looking at the crop again.
   - **A bar that is too long usually has fast notes read one beam short.** Count the beams on every group of short notes: one beam is an eighth, two a sixteenth, three a thirty-second. Ornamental figures written out inside one beat (turns, mordents, quick runs between two longer notes) are often thirty-seconds, or a tuplet with a small number over it.
   - Fix a bar from what the crop shows, never by stretching or shortening notes until it fits. If the crop doesn't settle it, keep your best reading and mark the bar uncertain.
6. **Mark what you are unsure of**, with a `?` in the text (e.g. `E5?`), instead of guessing silently. Pay most attention to ledger-line notes, accidentals in dense chords, inner and bass voices, and tuplets.
   - **Never fill in a note from what the harmony or style "should" be.** Transcribe only what you can see. If you can't read a note, write `??` and ask. A transcription completed from harmonic expectation turns the analysis into a self-fulfilling guess, and it hides exactly the unusual notes the student most needs to discuss.
7. **Show it back on a staff.** Draw the transcription on the score page (score-page.md), with the pitches also written out in text, and ask the student to compare it with their score bar by bar. List the notes you marked uncertain.
8. **Analyze only after the student confirms** or corrects the transcription. If they correct a note, update the staff before you go on.

If the image is blurry, cropped, or very dense, ask for a closer crop of the bars in question (one system at a time works best) before transcribing.

### Accuracy

A blind test (2026-10) had Claude transcribe clean engraved excerpts from images, scored against the MusicXML, using the full edition of this skill, whose bundled scripts did the cropping and straightening. The results are in [docs/score-reading-test.md](https://github.com/jaeleeps/music-theory/blob/main/docs/score-reading-test.md) in the repository. In short:

| Image | How it was read | Exact notes correct (4 excerpts: melody, Bach chorale, Clara Schumann piano, Joplin piano) |
|---|---|---|
| Clean engraving (like a good PDF) | zoom allowed | 96–100% each |
| Phone-photo quality (small, tilted, blurred) | whole image, no zoom | 91%, 80%, **17%**, **58%** |
| The same phone photos (piano excerpts) | zoomed crops | **100%** and **98%** |

- **Zooming is what makes image reading work.** Without it, dense piano writing on a photo was mostly wrong. With enlarged crops of the same photo, it was nearly perfect.
- Without zoom, the readers filled in notes they couldn't see from the "likely harmony". That is why step 6 forbids it.
- Notes marked uncertain were wrong far more often than notes marked sure, so the uncertainty marks are worth showing the student.
- Caveats: the excerpts were short (4–8 bars) and digitally engraved, two of them are famous (the reader may have recognized them), and real scans of old editions are harder. Crops you make yourself may be less consistent than the full edition's. Treat even a zoomed transcription as a draft for the student to check.

Tell the student roughly what to expect when they send an image of a dense passage, so they check the transcription properly.
