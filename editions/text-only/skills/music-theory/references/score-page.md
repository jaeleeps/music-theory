# The score page

Musical examples go on one HTML artifact, the score page, which draws each example on a staff with abcjs and plays it back. Write the page yourself, following this description. Keep it the same from example to example: when the student asks for a change, update the same artifact instead of making a new one.

## What the page holds

- A title (`<h1>`) and a one-line introduction.
- One `<section class="example">` per example, in this order:
  1. a heading (`<h2>`) naming the example;
  2. a caption saying what to notice;
  3. the ABC inside `<script type="text/vnd.abc"> … </script>`. A script element keeps the text exactly as typed, including the `\n` in figured bass. Never put ABC inside a JavaScript string: `\n` would become a line break and break the parse;
  4. the pitches in text, in `<p class="notes">` (e.g. `S: D5 E♭5 D5 | C5`), so the student can check the notation.
- Several related examples go on one page.

## How it works

- **Library:** load abcjs **6.7.1**, the version abc-notation.md was checked against, from `https://cdnjs.cloudflare.com/ajax/libs/abcjs/6.7.1/abcjs-basic-min.js`, at the end of the body. If `window.ABCJS` is missing (the library didn't load), show the ABC source as text in place of each staff.
- **Drawing:** for each `text/vnd.abc` script element, add a `<div class="paper">` after it and draw into it with `ABCJS.renderAbc(div, abc, { responsive: "resize", add_classes: true })`. It returns a list; the first item is the drawn tune.
- **Warnings:** if the drawn tune has `warnings`, show them under the staff in a red box headed "Notation warnings (this example may be drawn wrong)", with any HTML tags stripped. Never hide them: a warning means the ABC is wrong.
- **Play and Stop buttons** under each staff. Take the tempo from the `Q:` line (the number after `=`, or 80 if there is none). Play needs no sound files: `tune.setUpAudio()` returns tracks of note events, each with `cmd`, `pitch` (a MIDI number), and `start` and `duration` in whole notes. Play each `note` event with a Web Audio oscillator (a triangle wave, frequency `440 × 2^((pitch − 69) / 12)`), with a short fade in and out so notes don't click. Stop silences everything that is playing, and Play stops any earlier playback first. Create the audio context on the first click (browsers block sound until the user acts).

## How it looks

- Light and dark mode: page colours as CSS variables on `:root`, redefined under `@media (prefers-color-scheme: dark)`.
- **The staff always sits on a light "paper" card** (white background, dark ink), also in dark mode: abcjs draws with `currentColor`, so dark mode's light text would draw light notes on light paper.
- A readable serif for the text, a max width of about 860 px, comfortable spacing between examples, and buttons in one accent colour. Let the paper scroll sideways (`overflow-x: auto`) on narrow screens rather than shrinking the music.

## Telling the student

Say that the page has a **Play** button, and that a red warning box means a notation error. If they report a warning or something that looks wrong, fix the ABC.
