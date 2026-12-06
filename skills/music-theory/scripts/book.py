"""Clean up a photo of a page in an open book: cut away the facing page, and straighten curled staff lines.

Used by zoom.py --book. Needs numpy. A port of music-web's server/src/dewarp.ts
(musicColumns and dewarp), which prepares book photos for its recognizers;
keep the two in step.

- music_columns(): a page photographed in an open book has the facing page's
  staves in view. Staff lines stop at the gutter, so columns crossed by (almost)
  none split the picture into blocks; the one in the middle is the page, and the
  cut is made in the fold beside it, a little outside where the page's own
  lines start, so the brace, clefs and key signature stay.
- dewarp(): an open book's pages climb out of the gutter, so staff lines bend.
  Each line is followed as a chain of short dark runs across narrow vertical
  strips; how far it sits from its usual height in each strip says how far the
  paper was lifted there, and each column is shifted back by that amount. A page
  whose lines are already straight comes back unchanged.
"""
import math

import numpy as np

ANALYSIS_WIDTH = 1600  # width the lines are looked for at: staff lines stay a pixel or two thick
STRIPS = 64
LINE_INK = 0.5  # a strip row is part of a staff line when this share of it is ink
MIN_SPAN = 0.4  # a line must be followed across this share of the strips to count
MIN_LINES = 5  # fewer lines than this (one staff) give too little to go on
MIN_BEND = 1.5  # bends under this many analysis pixels are left alone
GUTTER_DIP = 0.3  # a strip with under this share of the staff lines on both sides of it is a gutter
INK_DARK = 0.8  # ink is darker than this share of its neighbourhood's mean
FAINT_INK_DARK = 0.9  # ... or this, for faint lines, when that finds FAINT_GAIN times the line candidates
FAINT_GAIN = 4
REACH_LINES = 3  # the page's staves start where this many lines followed out from its first strips reach
STAFF_MARGIN = 1.5  # spacings left beyond the staves' ends for the brace
TILT = 0.03  # a photo whose lines slope this much, where no gutter is found, is sheared level and looked at again


def jround(v):
    """JavaScript's Math.round (halves go up), so cuts match the server's."""
    return math.floor(v + 0.5)


def prepare(gray):
    """gray: a 2-D uint8 array. Returns (array, cut, bend): the page cut at the fold and straightened,
    cut as (left, right) columns of the input or None, and the bend undone in pixels (0 if none)."""
    cut = music_columns(gray)
    page = gray[:, cut[0]:cut[1]] if cut else gray
    out, bend = dewarp(page)
    return out, cut, bend


def staff_spacing(image):
    """The distance between two staff lines in pixels, from the thin ink rows found strip by strip, or None."""
    scale = min(1, ANALYSIS_WIDTH / image.shape[1])
    small = shrink(image, scale) if scale < 1 else image
    spacing = interline(staff_rows(small)[1])
    return spacing / scale if spacing else None


def dewarp(image):
    """image straightened, and the bend undone in pixels (0 when it came back unchanged)."""
    height, width = image.shape
    scale = min(1, ANALYSIS_WIDTH / width)
    small = shrink(image, scale) if scale < 1 else image
    _, strips, _ = staff_rows(small)
    spacing = interline(strips)
    if not spacing:
        return image, 0
    tracks = distinct([t for t in follow(strips, spacing) if span(t) >= MIN_SPAN * STRIPS])
    if len(tracks) < MIN_LINES:
        return image, 0

    # Per track and strip: how far the line sits below its usual height.
    raw = []
    for t in tracks:
        usual = median([y for y in t if y is not None])
        raw.append((usual, [None if y is None else y - usual for y in t]))
    raw.sort(key=lambda o: o[0])
    # The paper bends as one smooth sheet: each strip gets a straight-line fit of
    # lift against height over every line, refitted without points that followed
    # the wrong line; the fits then vary smoothly across the strips.
    fits = []
    for s in range(STRIPS):
        points = [(usual, d[s]) for usual, d in raw if d[s] is not None]
        fit = line(points)
        for _ in range(3):
            if not fit:
                break
            a, b = fit
            kept = [(y, d) for y, d in points if abs(d - (a + b * y)) <= spacing * 0.3]
            if len(kept) == len(points):
                break
            points = kept
            fit = line(points)
        fits.append(fit)
    if sum(1 for f in fits if f) < STRIPS / 2:
        return image, 0
    a = np.array(smooth(fill([f[0] if f else None for f in fits])))
    b = np.array(smooth(fill([f[1] if f else None for f in fits])))
    rows = small.shape[0]
    bend = float(np.max(np.maximum(np.abs(a), np.abs(a + b * (rows - 1)))))
    if bend < MIN_BEND:
        return image, 0
    field = (a[:, None] + b[:, None] * np.arange(rows)[None, :]).astype(np.float32).astype(np.float64)

    # Linear between strip centres, held beyond the outer ones.
    strip_width = small.shape[1] / STRIPS
    sx = np.clip(np.arange(width) * scale / strip_width - 0.5, 0, STRIPS - 1)
    s0 = np.floor(sx).astype(np.int64)
    s1 = np.minimum(STRIPS - 1, s0 + 1)
    fx = sx - s0
    src_img = image.astype(np.float64)
    out = np.empty_like(image)
    cols = np.arange(width)
    for y0 in range(0, height, 256):  # in bands of rows, to keep memory small
        ys = np.arange(y0, min(height, y0 + 256))
        r = np.minimum(rows - 1, np.floor(ys * scale).astype(np.int64))
        shift = (field[s0[None, :], r[:, None]] * (1 - fx) + field[s1[None, :], r[:, None]] * fx) / scale
        src = ys[:, None] + shift
        top = np.floor(src).astype(np.int64)
        fy = src - top

        def at(yy):
            inside = (yy >= 0) & (yy < height)
            return np.where(inside, src_img[np.clip(yy, 0, height - 1), cols[None, :]], 255.0)

        out[ys[0]:ys[-1] + 1] = np.floor(at(top) * (1 - fy) + at(top + 1) * fy + 0.5).astype(np.uint8)
    return out, bend / scale


def line(points):
    """Least-squares d = a + b*y, or None for fewer than 3 points or a single height."""
    if len(points) < 3:
        return None
    n = len(points)
    my = sum(y for y, _ in points) / n
    md = sum(d for _, d in points) / n
    sxy = sum((y - my) * (d - md) for y, d in points)
    sxx = sum((y - my) ** 2 for y, _ in points)
    if sxx == 0:
        return None
    b = sxy / sxx
    return md - b * my, b


def music_columns(image):
    """(left, right): the columns of the page's music when the photo shows a facing page too, else None."""
    width = image.shape[1]
    scale = min(1, ANALYSIS_WIDTH / width)
    small = shrink(image, scale) if scale < 1 else image
    columns = columns_in(image, small, scale)
    if columns:
        return columns
    # A tilted photo's lines may not be found at all: it is looked at again sheared
    # level (each column moved up or down, so the columns found are the picture's).
    # Only then, since the facing page often slopes another way.
    slope = tilt(small)
    return columns_in(image, shear(small, slope), scale) if abs(slope) >= TILT else None


def columns_in(image, small, scale):
    ink, strips, _ = staff_rows(small)
    spacing = interline(strips)
    if not spacing:
        return None
    sh, sw_px = small.shape

    # How many strips in a row each peak's line runs through, to the left and to the right.
    def near(s, y):
        for j, p in enumerate(strips[s]):
            if abs(p - y) <= spacing * 0.35:
                return j
        return -1

    left = [[1] * len(p) for p in strips]
    right = [[1] * len(p) for p in strips]
    for s in range(1, STRIPS):
        for i, y in enumerate(strips[s]):
            j = near(s - 1, y)
            if j >= 0:
                left[s][i] = left[s - 1][j] + 1
    for s in range(STRIPS - 2, -1, -1):
        for i, y in enumerate(strips[s]):
            j = near(s + 1, y)
            if j >= 0:
                right[s][i] = right[s + 1][j] + 1
    # Staff lines: runs across a tenth of the picture or more (text and beams are shorter).
    covered = [sum(1 for i in range(len(p)) if left[s][i] + right[s][i] - 1 >= STRIPS / 10) for s, p in enumerate(strips)]

    # Blocks of staves, split only at a gutter: where (almost) no staff line runs,
    # or far fewer than on either side. A busy passage hides some lines, not most.
    def most(a, b):
        return max([0] + covered[max(0, a):max(0, b)])

    def gutter(s):
        return covered[s] < 2 or covered[s] < GUTTER_DIP * min(most(s - 6, s), most(s + 1, s + 7))

    blocks = []
    for s in range(STRIPS):
        if gutter(s):
            continue
        if blocks and blocks[-1]["to"] == s - 1:
            last = blocks[-1]
            last.update(to=s, lines=last["lines"] + covered[s], most=max(last["most"], covered[s]))
        else:
            blocks.append({"from": s, "to": s, "lines": covered[s], "most": covered[s]})
    pages = [b for b in blocks if b["most"] >= MIN_LINES]
    if len(pages) < 2:
        return None
    # The page photographed is the one in the middle of the picture; else the one with more music.
    centre = STRIPS / 2
    main = next((b for b in pages if b["from"] <= centre <= b["to"]), None)
    if main is None:
        main = pages[0]
        for b in pages[1:]:
            if b["lines"] > main["lines"]:
                main = b

    # Cut in the fold, where the fewest lines run between the pages; strips are
    # searched from the page outward, and the first of equal minimums is nearest it.
    def fold(ss):
        at = ss[0]
        for s in ss[1:]:
            if covered[s] < covered[at]:
                at = s
        return at

    before = [b for b in pages if b["to"] < main["from"]]
    before = before[-1] if before else None
    after = next((b for b in pages if b["from"] > main["to"]), None)
    width = image.shape[1]
    strip = width / STRIPS
    sw = sw_px / STRIPS

    # Staff lines are not found through clefs and key signatures, so the page's
    # staves can start a strip or two before the first line found: the cut moves
    # out to a little beyond where the page's lines, followed pixel by pixel,
    # start (or end), but not into the strip beside the facing page's lines.
    def line_ends(a, b, direction):
        ends = []
        for s in range(a, b + 1):
            x = jround((s + 0.5) * sw)
            for y0 in strips[s]:
                end = line_end(ink, x, jround(y0), direction, spacing)
                if abs(end - x) >= sw:  # a speck that cannot be followed a strip's width is no line
                    ends.append(end)
        return sorted(ends, reverse=direction == 1)  # the outermost first

    # Most of the lines running on into the other block: one page whose lines only seemed to stop.
    def across(ends, crosses):
        return sum(1 for x in ends if crosses(x)) * 2 > len(ends)

    lo = 0
    if before:
        ends = line_ends(main["from"], min(main["to"], main["from"] + 3), -1)
        lo = math.floor(fold(list(range(before["to"] + 1, main["from"]))[::-1]) * strip)
        if across(ends, lambda x: x < (before["to"] + 1) * sw):
            lo = 0
        elif len(ends) >= REACH_LINES:
            lo = min(lo, max(math.floor((before["to"] + 2) * strip),
                             math.floor((ends[REACH_LINES - 1] - spacing * STAFF_MARGIN) / scale)))
    hi = width
    if after:
        ends = line_ends(max(main["from"], main["to"] - 3), main["to"], 1)
        hi = min(width, math.ceil((fold(list(range(main["to"] + 1, after["from"]))) + 1) * strip))
        if across(ends, lambda x: x >= after["from"] * sw):
            hi = width
        elif len(ends) >= REACH_LINES:
            hi = max(hi, min(math.ceil((after["from"] - 1) * strip),
                             math.ceil((ends[REACH_LINES - 1] + spacing * STAFF_MARGIN) / scale)))
    return None if lo == 0 and hi == width else (lo, hi)


def tilt(image):
    """The slope of the lines: the shear (up to 0.16 either way) under which the ink falls into the sharpest rows."""
    height, width = image.shape
    ys, xs = np.nonzero(binarize(image))
    xs = xs - width / 2
    margin = math.ceil(0.16 * width)
    # Level first: a slope must do better than that.
    best_slope, best_score = 0.0, -1.0
    for step in [0] + [v for i in range(1, 33) for v in (i, -i)]:
        slope = step * 0.005
        rows = np.floor(ys - slope * xs + 0.5).astype(np.int64) + margin
        counts = np.bincount(rows, minlength=height + 2 * margin).astype(np.float64)
        score = float(np.dot(counts, counts))
        if score > best_score:
            best_slope, best_score = slope, score
    return best_slope


def shear(image, slope):
    """image with each column moved up by slope times its distance right of the middle: such lines come out level."""
    height, width = image.shape
    shift = slope * (np.arange(width) - width / 2)
    # The nearest row, not a blend of two: a thin line blended over two rows is too faint to be ink.
    src = np.floor(np.arange(height)[:, None] + shift[None, :] + 0.5).astype(np.int64)
    inside = (src >= 0) & (src < height)
    out = image[np.clip(src, 0, height - 1), np.arange(width)[None, :]]
    return np.where(inside, out, 255).astype(np.uint8)


def line_end(ink, x, y, direction, spacing):
    """Where a staff line through (x, y) ends going left (-1) or right (1): followed column by column,
    a pixel up or down at a time as the page bends, over gaps up to a spacing (a clef crossing it)."""
    height, width = ink.shape
    last = x
    at = x
    while 0 <= at < width and abs(at - last) <= spacing:
        for d in (0, -1, 1):
            if 0 <= y + d < height and ink[y + d, at]:
                y += d
                last = at
                break
        at += direction
    return last


def staff_rows(small):
    """The picture's ink and its staff-line candidates per strip. A blurred photo of thin lines leaves them
    just short of the usual darkness; when a looser darkness finds far more candidates continuing from
    strip to strip (staff lines do, specks do not), that reading is taken instead."""
    def read(dark):
        ink = binarize(small, dark)
        strips = [line_peaks(ink, s) for s in range(STRIPS)]
        continuing = 0
        for s in range(STRIPS - 1):
            nxt = np.array(strips[s + 1])
            continuing += sum(1 for y in strips[s] if nxt.size and np.any(np.abs(y - nxt) <= 1))
        return ink, strips, continuing

    usual = read(INK_DARK)
    loose = read(FAINT_INK_DARK)
    if loose[2] >= FAINT_GAIN * usual[2]:
        return loose[0], loose[1], True
    return usual[0], usual[1], False


def shrink(image, scale):
    """Box-filter downscale."""
    h, w = image.shape
    width, height = max(1, jround(w * scale)), max(1, jround(h * scale))
    fx, fy = w / width, h / height

    def bounds(n, f):
        lo = np.floor(np.arange(n) * f).astype(np.int64)
        hi = np.maximum(lo + 1, np.floor((np.arange(n) + 1) * f).astype(np.int64))
        return lo, hi

    x0, x1 = bounds(width, fx)
    y0, y1 = bounds(height, fy)
    sums = np.zeros((h + 1, w + 1))
    sums[1:, 1:] = image.astype(np.float64).cumsum(0).cumsum(1)
    total = sums[y1][:, x1] - sums[y0][:, x1] - sums[y1][:, x0] + sums[y0][:, x0]
    area = (y1 - y0)[:, None] * (x1 - x0)[None, :]
    return np.floor(total / area).astype(np.uint8)


def binarize(image, dark=INK_DARK):
    """Ink where a pixel is clearly darker than its neighbourhood, so shading and gutter shadow drop out."""
    height, width = image.shape
    sums = np.zeros((height + 1, width + 1))
    sums[1:, 1:] = image.astype(np.float64).cumsum(0).cumsum(1)
    r = max(4, jround(width / 80))
    y0 = np.maximum(0, np.arange(height) - r)
    y1 = np.minimum(height, np.arange(height) + r + 1)
    x0 = np.maximum(0, np.arange(width) - r)
    x1 = np.minimum(width, np.arange(width) + r + 1)
    area = (y1 - y0)[:, None] * (x1 - x0)[None, :]
    mean = (sums[y1][:, x1] - sums[y0][:, x1] - sums[y1][:, x0] + sums[y0][:, x0]) / area
    return (image < mean * dark).astype(np.uint8)


def line_peaks(ink, s, strips=STRIPS, share=LINE_INK):
    """Centres of the thin, nearly solid ink rows in strip s: staff-line candidates (beams and text are thicker)."""
    height, width = ink.shape
    x0, x1 = (s * width) // strips, ((s + 1) * width) // strips
    solid = ink[:, x0:x1].sum(1) >= share * (x1 - x0)
    peaks = []
    start = -1
    limit = max(3, height / 400)
    for y in range(height + 1):
        on = y < height and solid[y]
        if on and start < 0:
            start = y
        if not on and start >= 0:
            if y - start <= limit:
                peaks.append((start + y - 1) / 2)
            start = -1
    return peaks


def interline(strips):
    """The usual gap between neighbouring staff lines, from the gaps seen within strips."""
    gaps = [b - a for p in strips for a, b in zip(p, p[1:]) if b - a >= 3]
    if len(gaps) < 20:
        return None
    g = np.sort(np.array(gaps))
    tol = np.maximum(1, g * 0.1)
    # The most common small gap: within a staff, lines are evenly spaced.
    counts = np.searchsorted(g, g + tol, side="right") - np.searchsorted(g, g - tol, side="left")
    return float(g[int(np.argmax(counts))])


def follow(strips, spacing):
    """Chains peaks into lines from the middle strip outwards, each step within a fraction of the spacing."""
    mid = STRIPS // 2
    tolerance = spacing * 0.35
    tracks = []
    for start in strips[mid]:
        track = [None] * STRIPS
        track[mid] = start
        for step in (-1, 1):
            y, slope, missed = start, 0.0, 0
            s = mid + step
            while 0 <= s < STRIPS and missed <= 3:
                guess = y + slope * (missed + 1)
                found = None
                for p in strips[s]:
                    if abs(p - guess) <= tolerance and (found is None or abs(p - guess) < abs(found - guess)):
                        found = p
                if found is None:
                    missed += 1
                else:
                    slope = slope * 0.5 + (found - y) / (missed + 1) * 0.5
                    y, missed = found, 0
                    track[s] = found
                s += step
        tracks.append(track)
    return tracks


def span(track):
    return sum(1 for y in track if y is not None)


def distinct(tracks):
    """Two chains that share several peaks are one line followed twice; the longer stays."""
    kept = []
    for t in sorted(tracks, key=span, reverse=True):
        if not any(sum(1 for s, y in enumerate(t) if y is not None and y == k[s]) >= 3 for k in kept):
            kept.append(t)
    return kept


def fill(track):
    """Gaps filled linearly between known heights, and held beyond the ends."""
    known = [s for s, y in enumerate(track) if y is not None]
    if not known:
        return [0.0] * len(track)
    out = []
    for s, y in enumerate(track):
        if y is not None:
            out.append(y)
            continue
        after = next((k for k in known if k > s), None)
        before = next((k for k in reversed(known) if k < s), None)
        if before is None:
            out.append(track[after])
        elif after is None:
            out.append(track[before])
        else:
            t = (s - before) / (after - before)
            out.append(track[before] * (1 - t) + track[after] * t)
    return out


def smooth(d):
    """A three-strip running median, then mean: one stray peak does not kink a line."""
    n = len(d)
    med = [median([d[max(0, i - 1)], d[i], d[min(n - 1, i + 1)]]) for i in range(n)]
    return [(med[max(0, i - 1)] + med[i] + med[min(n - 1, i + 1)]) / 3 for i in range(n)]


def median(values):
    v = sorted(values)
    m = len(v) >> 1
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2
