"""Start and end of every lesson line, from the time of each spoken word (words.py): a line starts just before its first
word and ends just after its last one, and never reaches a word of another line, not even one that is in no line.
A line longer than 8 words is cut at a comma; with no comma it stays whole, however long.
A line is also cut at the end of a sentence (. ! ?) where the speaker changes ("Goodness me! | Daddy! Daddy!"),
never inside a sentence. A "|" in the text of a line is a cut made by hand: the line is cut there."""
import difflib
import re

MAX_WORDS = 8          # a longer line is cut at a comma, when it has one
MIN_PIECE = 3          # words, at least, on each side of the cut
BEFORE, AFTER = 0.12, 0.25   # silence kept around a line, when there is that much


def norm(word):
    return re.sub(r"[^a-z0-9']", "", word.lower().replace("’", "'"))


def alike(a, b):
    """0 = the same word, up to 1 = nothing in common."""
    if a == b:
        return 0
    if a and b and a.split("'")[0] == b.split("'")[0]:   # I / I've
        return 0.2
    return 1 - difflib.SequenceMatcher(None, a, b).ratio() if a and b else 1


def match(tokens, span, words):
    """Pair the lesson's words with the spoken ones, both in order. span: (start, end) of the line each word is in.
    Returns the index in `words` for each token, or None."""
    n, m, far = len(tokens), len(words), 1.5
    T, W = [norm(t) for t in tokens], [norm(w[2]) for w in words]
    INF = 1e9
    cost, back, seen = [0.0] * (m + 1), [], {}
    for i in range(1, n + 1):
        row, b = [cost[0] + 1] + [INF] * m, bytearray(m + 1)   # b: 1 = token unmatched, 2 = word skipped, 3 = paired
        b[0] = 1
        for j in range(1, m + 1):
            best, how = cost[j] + 1, 1
            c = row[j - 1] + 0.25
            if c < best:
                best, how = c, 2
            w, (a, z) = words[j - 1][0], span[i - 1]
            off = max(a - w, w - z, 0)      # how far outside its line
            if off < far:
                k = (T[i - 1], W[j - 1])
                if k not in seen:
                    seen[k] = alike(*k)
                if seen[k] < 0.6:
                    c = cost[j - 1] + seen[k] + off * 0.2
                    if c < best:
                        best, how = c, 3
            row[j], b[j] = best, how
        cost = row
        back.append(b)
    j = min(range(m + 1), key=lambda j: cost[j])
    pair, i = [None] * n, n
    while i:
        how = back[i - 1][j]
        if how == 3:
            pair[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif how == 2:
            j -= 1
        else:
            i -= 1
    return pair


def cut_long(tokens, marks=()):
    """[(from, to)] pieces of a line: where a "|" was put by hand, then a piece longer than MAX_WORDS at a comma
    (the comma that gives the most even pieces, none shorter than MIN_PIECE words)."""
    def at_commas(lo, hi):
        if hi - lo <= MAX_WORDS:
            return [(lo, hi)]
        options = [i for i in range(lo + MIN_PIECE, hi - MIN_PIECE + 1) if tokens[i - 1].endswith(",")]
        if not options:
            return [(lo, hi)]
        i = min(options, key=lambda i: abs((i - lo) - (hi - i)))
        return at_commas(lo, i) + at_commas(i, hi)

    edges = sorted({0, len(tokens), *marks})
    return [piece for lo, hi in zip(edges, edges[1:]) for piece in at_commas(lo, hi)]


def speaker_changes(ts, pair, words):
    """Places in a line, after a token that ends a sentence, where the word before and the word after were said by
    different speakers. pair: the spoken word of each token or None. Words without a speaker never cut."""
    who = [words[x][3] if x is not None and len(words[x]) > 3 else None for x in pair]
    cuts = []
    for i in range(1, len(ts)):
        if not re.search(r"[.!?][\"”]?$", ts[i - 1]) or re.match(r"(Mr|Mrs|Ms|Dr|Mt)\.$", ts[i - 1]):
            continue
        before = next((w for w in reversed(who[:i]) if w), None)
        after = next((w for w in who[i:] if w), None)
        if before and after and before != after:
            cuts.append(i)
    return cuts


def time_lines(lines, words):
    """lines: [{s, e, t}] with rough times. Returns them cut and timed; a line that was not heard keeps its rough
    time and gets "unsure": True."""
    tokens, span, spans, by_hand = [], [], [], []
    for L in lines:
        ts, marks = [], []
        for x in L["t"].split():
            if x == "|":
                marks.append(len(ts))
            else:
                ts.append(x)
        by_hand.append(marks)
        spans.append((len(tokens), len(tokens) + len(ts)))
        tokens += ts
        span += [(L["s"], L["e"])] * len(ts)
    pair = match(tokens, span, words)
    out = []
    for L, (a, b), marks in zip(lines, spans, by_hand):
        p = pair[a:b]
        known = [k for k, x in enumerate(p) if x is not None]
        if len(known) < max(1, (b - a) / 2):
            out.append({**L, "t": L["t"].replace(" | ", " "), "unsure": True})
            continue
        # tokens without a partner: the spoken words left between their neighbours
        first, last = list(p), list(p)
        for k in range(len(p)):
            if p[k] is None:
                lo = max((x for x in known if x < k), default=None)
                hi = min((x for x in known if x > k), default=None)
                first[k] = last[k] = None
                if lo is not None and hi is not None and p[hi] - p[lo] > 1:
                    first[k], last[k] = p[lo] + 1, p[hi] - 1
                elif lo is not None:
                    first[k] = last[k] = p[lo]
                else:
                    first[k] = last[k] = p[hi]
        ts = tokens[a:b]
        marks = sorted({*marks, *speaker_changes(ts, p, words)})
        for lo, hi in cut_long(ts, marks):
            i, j = first[lo], last[hi - 1]
            s, e = words[i][0], words[j][1]
            before = max((w[1] for w in words[max(0, i - 3):i]), default=0)
            after = words[j + 1][0] if j + 1 < len(words) else e + 9
            # words at the edge that were not recognised: leave time for them
            miss1 = next((k for k in range(hi - lo) if p[lo + k] is not None), 0)
            miss2 = next((k for k in range(hi - lo) if p[hi - 1 - k] is not None), 0)
            s = max(s - 0.35 * miss1, min(s, before + 0.02)) if i == first[lo] and miss1 and p[lo] is None else s
            e = min(e + 0.45 * miss2, max(e, after - 0.02)) if miss2 else e
            out.append({"s": round(s - max(0, min(BEFORE, (s - before) / 2)), 2), "e": round(e + max(0, min(AFTER, (after - e) / 2)), 2),
                        "t": " ".join(ts[lo:hi]), **({"unsure": True} if miss1 or miss2 else {})})
    for a, b in zip(out, out[1:]):   # room left for an unrecognised word may reach into the line before
        if b["s"] < a["e"] < b["e"] and b["s"] > a["s"] + 0.5:
            a["e"] = b["s"]
    return out
