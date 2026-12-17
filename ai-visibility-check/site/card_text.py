"""Fit SVG text lines inside a box without a browser: word wrap, then a smaller size, then a last-resort squeeze.

Widths come from a fixed table: for each character, the widest advance (1/1000 em) among the fonts a viewer
may end up with for `font-family="Inter, Segoe UI, Arial, sans-serif"`. Measured with PIL on
DejaVu Sans (the Linux `sans-serif` fallback, the widest), Liberation Sans (Arial metrics) and Inter
(ExtraBold for weight 800, Regular for 400). `tests/test_city_card_fit.py` re-measures the table when the
fonts are installed. A character outside the table counts as the widest glyph.
"""

_CHARS = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~\u00b7'
_BOLD = [349, 457, 587, 838, 696, 1030, 873, 355, 458, 458, 583, 838, 380, 472, 380, 400, 696, 696, 696, 696, 696,
         696, 696, 696, 696, 696, 400, 400, 838, 838, 838, 611, 1037, 774, 763, 744, 831, 684, 684, 821, 837, 373, 590,
         775, 638, 996, 837, 851, 733, 851, 771, 721, 683, 813, 774, 1104, 771, 752, 726, 458, 400, 458, 838, 557, 500,
         675, 716, 596, 716, 679, 436, 716, 712, 343, 343, 666, 343, 1042, 712, 688, 716, 716, 494, 596, 479, 712, 652,
         924, 646, 652, 583, 712, 388, 712, 838, 380]
_REGULAR = [318, 401, 466, 838, 642, 982, 780, 300, 391, 391, 501, 838, 318, 460, 318, 361, 637, 637, 637, 637, 646,
            637, 637, 637, 637, 637, 337, 337, 838, 838, 838, 557, 1016, 690, 687, 731, 771, 667, 611, 778, 752, 295,
            571, 672, 566, 904, 754, 788, 667, 788, 723, 667, 646, 745, 690, 989, 686, 679, 686, 391, 361, 391, 838,
            557, 500, 613, 635, 572, 635, 616, 371, 635, 634, 278, 278, 580, 278, 975, 634, 612, 635, 635, 412, 528,
            393, 634, 592, 819, 592, 592, 553, 637, 337, 637, 838, 334]
WIDTHS = {"bold": dict(zip(_CHARS, _BOLD)), "regular": dict(zip(_CHARS, _REGULAR))}
_WIDEST = max(_BOLD + _REGULAR)
ASCENT, DESCENT, LEADING = 0.97, 0.25, 1.15      # of the font size; covers the tallest fallback (bbox 0.96/0.24 in Chrome)


def weight_class(weight):
    return "bold" if int(weight) >= 600 else "regular"


def width(text, size, weight):
    table = WIDTHS[weight_class(weight)]
    return sum(table.get(c, _WIDEST) for c in text) * size / 1000


def _wrap(words, size, weight, max_w):
    lines = []
    for w in words:
        if lines and width(lines[-1] + " " + w, size, weight) <= max_w:
            lines[-1] += " " + w
        else:
            lines.append(w)
    return lines


def _place(n, size, anchor, top, bottom, keep_anchor):
    """First baseline for n lines, or None if the block cannot sit between top and bottom."""
    lead = size * LEADING
    y0 = anchor if keep_anchor else min(anchor, bottom - DESCENT * size - (n - 1) * lead)
    if y0 - ASCENT * size < top or y0 + (n - 1) * lead + DESCENT * size > bottom:
        return None
    return y0


def fit(text, *, weight, sizes, max_w, anchor, top, bottom, keep_anchor=False):
    """-> (size, [(y, line, squeeze_to_or_None)]). Tries each size (largest first) with word wrap; the first
    size whose lines all fit max_w and whose block fits [top, bottom] wins. If none does, the smallest size is
    used, lines are merged until the block fits, and any line still too wide gets squeezed to max_w."""
    words = text.split(" ")
    lead = lambda s: s * LEADING
    for size in sizes:
        lines = _wrap(words, size, weight, max_w)
        y0 = _place(len(lines), size, anchor, top, bottom, keep_anchor)
        if y0 is not None and all(width(ln, size, weight) <= max_w for ln in lines):
            return size, [(round(y0 + i * lead(size), 1), ln, None) for i, ln in enumerate(lines)]
    size = sizes[-1]
    lines = _wrap(words, size, weight, max_w)
    while len(lines) > 1 and _place(len(lines), size, anchor, top, bottom, keep_anchor) is None:
        i = min(range(len(lines) - 1), key=lambda k: width(lines[k] + " " + lines[k + 1], size, weight))
        lines[i:i + 2] = [lines[i] + " " + lines[i + 1]]
    y0 = _place(len(lines), size, anchor, top, bottom, keep_anchor) or anchor
    return size, [(round(y0 + i * lead(size), 1), ln, max_w if width(ln, size, weight) > max_w else None)
                  for i, ln in enumerate(lines)]
