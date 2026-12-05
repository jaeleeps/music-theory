#!/usr/bin/env python3
"""Check that every bar of an ABC tune adds up to its meter, voice by voice.

Counting bars by eye is where transcriptions go wrong: a run of thirty-seconds
read as sixteenths makes the bar too long, and it is easy to miss on a long
page. This adds up each bar mechanically. Standard library only.

    python3 check_abc.py answer.abc
    python3 check_abc.py - < answer.abc

Prints one line per bar that does not fit, e.g.

    V:1 bar 1: 8 eighths, but M:3/4 holds 6

and exits with status 1 if there are any (0 if every bar fits). A short first
bar is taken as a pickup, and two short bars in a row that make one full bar
(a bar split at a repeat sign or double bar) are fine; both are only noted.
Bars inside a `&` overlay are checked separately for each layer. Multi-bar
rests (`Z`, `X`) are taken as full bars. A tuplet still open at a bar line is
reported too: `(3` counts notes, not lengths, so `(3z2C` takes the next bar's
first note into the triplet; write `(3:2:2z2C` for two notes.
"""
import re
import sys
from fractions import Fraction

UNITS = {Fraction(1, 1): "wholes", Fraction(1, 2): "halves", Fraction(1, 4): "quarters",
         Fraction(1, 8): "eighths", Fraction(1, 16): "sixteenths", Fraction(1, 32): "thirty-seconds"}

NOTE = re.compile(r"(\^{1,2}|_{1,2}|=)?([A-Ga-gzxyZX])([',]*)(\d*)(/*)(\d*)")
TUPLET = re.compile(r"\((\d)(?::(\d*))?(?::(\d*))?")
BAR = re.compile(r":*\[?\|+\]?:*|:*\|*\]:*|::|\[\|")


def parse_meter(text):
    text = text.strip()
    if text in ("C", ""):
        return Fraction(1)
    if text == "C|":
        return Fraction(1)
    if text.lower() == "none":
        return None
    m = re.match(r"\(?([\d+]+)\)?/(\d+)", text)
    if not m:
        return None
    return Fraction(sum(int(n) for n in m.group(1).split("+")), int(m.group(2)))


def parse_length(text):
    m = re.match(r"(\d+)/(\d+)", text.strip())
    return Fraction(int(m.group(1)), int(m.group(2))) if m else None


def note_length(digits, slashes, after):
    n = Fraction(int(digits)) if digits else Fraction(1)
    if slashes:
        if after:
            n /= int(after)
        else:
            n /= 2 ** len(slashes)
    return n


def tuplet_q(p, meter):
    if p in (2, 4, 8):
        return 3
    if p in (3, 6):
        return 2
    compound = meter is not None and meter.numerator % 3 == 0 and meter.numerator > 3
    return 3 if compound else 2


class Voice:
    def __init__(self, meter, unit, meter_text):
        self.meter = meter
        self.meter_text = meter_text
        self.unit = unit
        self.bars = []  # (bar number, layer totals, meter, meter text, unit), for bars that do not fit
        self.bar = 1
        self.layers = [Fraction(0)]
        self.content = False
        self.full = False  # a multi-bar rest fills the bar


def check(text):
    meter = Fraction(1)
    meter_text = "C"
    unit = None
    voices = {}
    current = "1"
    problems = []
    started = False

    def voice():
        nonlocal current
        if current not in voices:
            voices[current] = Voice(meter, unit or default_unit(meter), meter_text)
        return voices[current]

    def default_unit(m):
        return Fraction(1, 16) if m is not None and m < Fraction(3, 4) else Fraction(1, 8)

    def end_bar(v, tuplet=None):
        if not v.content:
            return
        if tuplet:
            problems.append(f"V:{current} bar {v.bar}: a tuplet is still open at the bar line, waiting for "
                            f"{tuplet[1]} more note{'s' if tuplet[1] > 1 else ''} (write (p:q:r with r = the notes it covers)")
        if not v.full and v.meter is not None and any(t != v.meter for t in v.layers):
            v.bars.append((v.bar, list(v.layers), v.meter, v.meter_text, v.unit))
        v.bar += 1
        v.layers = [Fraction(0)]
        v.content = False
        v.full = False

    for raw in text.splitlines():
        line = raw.split("%", 1)[0] if not raw.startswith("%%") else ""
        if not line.strip():
            continue
        field = re.match(r"^([A-Za-z]):(.*)$", line)
        if field and not line.startswith("|"):
            key, val = field.group(1), field.group(2)
            if key == "M":
                meter, meter_text = parse_meter(val), val.strip()
                if started:
                    voice().meter, voice().meter_text = meter, meter_text
            elif key == "L":
                unit = parse_length(val)
                if started:
                    voice().unit = unit
            elif key == "V":
                current = val.split()[0] if val.split() else "1"
                started = True
                voice()
            elif key == "K":
                started = True
            continue
        started = True
        i = 0
        tuplet = None  # [factor, notes left]
        broken = None  # factor for the next note
        last = None  # (voice, layer index, length) of the last note, for > and <
        while i < len(line):
            c = line[i]
            v = voice()
            if c == "[" and re.match(r"\[[A-Za-z]:", line[i:]):
                end = line.index("]", i)
                key, val = line[i + 1], line[i + 3:end]
                if key == "V":
                    current = val.split()[0]
                    voice()
                elif key == "M":
                    meter, meter_text = parse_meter(val), val.strip()
                    v.meter, v.meter_text = meter, meter_text
                elif key == "L":
                    unit = parse_length(val)
                    v.unit = unit
                i = end + 1
                continue
            if c == '"':
                i = line.index('"', i + 1) + 1
                continue
            if c in "!+" and line.find(c, i + 1) > i:
                i = line.index(c, i + 1) + 1
                continue
            if c == "{":
                i = line.index("}", i) + 1
                continue
            if c == "&":
                v.layers.append(Fraction(0))
                i += 1
                continue
            if c == "(" and i + 1 < len(line) and line[i + 1].isdigit():
                m = TUPLET.match(line, i)
                p = int(m.group(1))
                q = int(m.group(2)) if m.group(2) else tuplet_q(p, v.meter)
                r = int(m.group(3)) if m.group(3) else p
                tuplet = [Fraction(q, p), r]
                i = m.end()
                continue
            m = BAR.match(line, i)
            if m and m.group(0):
                end_bar(v, tuplet)
                i = m.end()
                while i < len(line) and (line[i].isdigit() or line[i] in ",-"):  # volta numbers
                    i += 1
                continue
            if c in "<>":
                n = len(re.match(r"[<>]+", line[i:]).group(0))
                short = Fraction(1, 2 ** n)
                lengthen, shorten = 2 - short, short
                if last:
                    lv, li, ll = last
                    first, second = (lengthen, shorten) if c == ">" else (shorten, lengthen)
                    lv.layers[li] += ll * (first - 1)
                    broken = second
                i += n
                continue
            if c == "[" and (i + 1 == len(line) or line[i + 1].isdigit() or "]" not in line[i:]):
                i += 1  # a volta ([1, [2) or a stray bracket
                while i < len(line) and (line[i].isdigit() or line[i] in ",-"):
                    i += 1
                continue
            if c == "[":
                end = line.find("]", i)
                inner = line[i + 1:end]
                m = NOTE.search(inner)
                after = re.match(r"(\d*)(/*)(\d*)", line[end + 1:])
                length = note_length(m.group(4), m.group(5), m.group(6)) if m else Fraction(1)
                length *= note_length(after.group(1), after.group(2), after.group(3))
                i = end + 1 + after.end()
                kind = "note"
            else:
                m = NOTE.match(line, i)
                if not m:
                    i += 1
                    continue
                kind = m.group(2)
                length = note_length(m.group(4), m.group(5), m.group(6))
                i = m.end()
                if kind == "y":
                    continue
                if kind in "ZX":
                    v.full = True
                    v.content = True
                    continue
            length *= v.unit
            if tuplet:
                length *= tuplet[0]
                tuplet[1] -= 1
                if tuplet[1] == 0:
                    tuplet = None
            if broken is not None:
                length *= broken
                broken = None
            v.layers[-1] += length
            v.content = True
            last = (v, len(v.layers) - 1, length)
    notes = []
    for name, v in voices.items():
        current = name
        end_bar(v)
        fmt = lambda x: str(x) if x.denominator == 1 else f"{float(x):g}"
        skip = set()
        last_bar = v.bar - 1
        pickup = None
        for k, (bar, layers, m, mtext, u) in enumerate(v.bars):
            if bar in skip:
                continue
            nxt = v.bars[k + 1] if k + 1 < len(v.bars) else None
            total = layers[0] if len(set(layers)) == 1 else None  # every & layer the same length
            if total is not None and total < m:
                if bar == 1:
                    pickup = total
                    notes.append(f"V:{name} bar 1 is a pickup ({fmt(total / u)} {UNITS.get(u, 'units')}).")
                    continue
                if bar == last_bar and pickup is not None and pickup + total == m:
                    notes.append(f"V:{name} the last bar completes the pickup.")
                    continue
                if nxt and nxt[0] == bar + 1 and len(set(nxt[1])) == 1 and total + nxt[1][0] == m:
                    notes.append(f"V:{name} bars {bar} and {bar + 1} make one bar between them.")
                    skip.add(bar + 1)
                    continue
            for i, total in enumerate(layers):
                if total == m:
                    continue
                layer = f" (& layer {i + 1})" if len(layers) > 1 else ""
                problems.append(f"V:{name} bar {bar}{layer}: {fmt(total / u)} {UNITS.get(u, f'units of {u}')}, "
                                f"but M:{mtext} holds {fmt(m / u)}")
    return problems, notes


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        sys.exit(2)
    text = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read()
    problems, notes = check(text)
    for p in problems:
        print(p)
    for n in notes:
        print(n)
    if not problems:
        print("Every bar fits its meter.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
