"""Start and end of every lesson line, from the time of each spoken word (words.py): a line starts just before its first
word and ends just after its last one, and never reaches a word of another line, not even one that is in no line.
Long lines are cut between two words: at the end of a sentence, a comma, a joining word or a pause.
A "|" in the text of a line is a cut made by hand: the line is cut there."""
import difflib
import re

MAX_WORDS = 8          # longer lines are cut
BREATH = 10            # up to this many words a line with no good place to cut stays whole
BEFORE, AFTER = 0.12, 0.25   # silence kept around a line, when there is that much
# a line never ends with one of these
LEAD = set("a an the of to in on at for from with by my your his her our their its and or but if so because that is are was "
           "were i you we they he she it's i'm i'll can could will would should must don't no very not need want out going gonna gotta "
           "have has be been this these those some any every".split())
STRICT = set("a an the my your his her our their its i'm i you we they he she to of".split())   # not even when nothing better is left
JOIN = set("or and but because if when so while until then where".split())
PREP = set("to from on in at with for about through into onto like by of after before that than as".split())
# a verb and its little word mean one thing together ("look after" = take care of): never cut between them
PHRASAL = set("""look:after,at,for,out get:up,on,off,out give:up,back pick:up put:on,away,back take:off,care turn:on,off
wake:up calm:down clean:up tidy:up find:out hurry:up sit:down stand:up come:on,back,in go:on,away watch:out
cheer:up hold:on hang:on""".replace("\n", " ").split())
PHRASAL = {(v, x) for item in PHRASAL for v, xs in [item.split(":")] for x in xs.split(",")}


def phrasal(left, word):
    """left: a verb in any form (looks, looked, looking, woke), word: the little word after it."""
    v = norm(left)
    forms = {v, v[:-1], v[:-2], v[:-3], v[:-3] + "e", v[:-2] + "e", {"woke": "wake", "got": "get", "gave": "give", "took": "take",
             "came": "come", "went": "go", "sat": "sit", "stood": "stand", "held": "hold", "hung": "hang", "found": "find"}.get(v, v)}
    return any((f, word) in PHRASAL for f in forms)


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


def cut_long(tokens, gap, marks=()):
    """[(from, to)] pieces of a line. marks: cuts made by hand. gap(i) = silence before token i in seconds."""
    def best(lo, hi):
        if hi - lo <= MAX_WORDS:
            return [(lo, hi)]
        options = choices(lo, hi, LEAD, 0.12)
        if not options and hi - lo > BREATH:
            options = choices(lo, hi, STRICT, 0)
        if not options:
            return [(lo, hi)]
        i = min(options)[1]
        return best(lo, i) + best(i, hi)

    def choices(lo, hi, never_last, least_gap):
        options = []
        for i in range(lo + 2, hi - 1):
            left, word, g = tokens[i - 1], norm(tokens[i]), min(gap(i), 0.5)
            sentence = re.search(r"[.!?][\"”]?$", left) and not re.match(r"(Mr|Mrs|Ms|Dr|Mt)\.$", left)
            if not sentence and (i - lo < 3 or hi - i < 3 or phrasal(left, word) or (norm(left) in never_last and not left.endswith(","))):
                continue
            kind = 0 if sentence else 1 if re.search(r"[,;:]$|--$|\.\.\.$", left) else 2 if word in JOIN else 3 if word in PREP else 4.5
            if g < least_gap and (kind > 4 or (kind == 3 and hi - lo <= BREATH and min(i - lo, hi - i) < 4)):
                continue
            uneven = abs((i - lo) - (hi - i)) / (hi - lo)
            options.append((kind + 2 * uneven - 6 * g, i))
        return options

    edges = sorted({0, len(tokens), *marks})
    return [piece for lo, hi in zip(edges, edges[1:])
            for piece in (best(lo, hi) if not marks or hi - lo > BREATH else [(lo, hi)])]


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
        gap = lambda k: words[first[k]][0] - words[last[k - 1]][1] if first[k] > last[k - 1] else 0
        for lo, hi in cut_long(ts, lambda k: max(0, gap(k)), marks):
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
