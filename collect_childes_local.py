#!/usr/bin/env python3
import argparse
import os
import re
import zipfile
import unicodedata

#Latin helpers
def is_latin_char(ch: str) -> bool:
    if not ch.isalpha():
        return True
    return "LATIN" in unicodedata.name(ch, "")

def latin_ratio(s: str) -> float:
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return 1.0
    latin = sum(1 for c in letters if is_latin_char(c))
    return latin / len(letters)

def looks_latin(s: str, threshold: float) -> bool:
    return latin_ratio(s) >= threshold

#chat parsing
SPEAKER_RE = re.compile(r"^\*([^:]+):\s*(.*)$")
def dep_re(dep: str):
    return re.compile(rf"^{re.escape(dep)}:\s*(.*)$", re.IGNORECASE)

BRACKET_CLEAN_RE = re.compile(
    r"""
    \[[^\]]*\]      |
    <[^>]*>         |
    \{[^}]*\}       |
    \([^)]+\)
""",
    re.VERBOSE,
)

#AT_TAG_RE = re.compile(r"@[\w-]+")


AT_TAG_RE = re.compile(
    r"""
    (?:
        @(?P<tag>[a-z]+)      # normal CHAT tag: @q, @i, @h
      | \b(?P<bare>q|h|i)\b   # orphaned tag after punctuation stripping
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)


ALLOWED_PUNCT = "’':@"
PUNCT_RE = re.compile(fr"[^\w\s{re.escape(ALLOWED_PUNCT)}]", re.UNICODE)

#time codes like those found in Brent corpus
TIME_CODE_RE = re.compile(r"\b\d+(?:[_:-]\d+)+\b")

#giberish tokens xxx or www
UNTRANSCRIBED_RE = re.compile(r"\b(?:x{3,}|w{3,}|a{3,}|m{3,})\b", re.IGNORECASE)

#attempt to clean a h in hess
#HESITATION_RE = re.compile(r"\b(?:e|h)\b", re.IGNORECASE)

#clean hanging q in Stephany corpus
#HANGING_Q_RE = re.compile(r"\b(?:q)\b", re.IGNORECASE)

APOSTROPHE_RE = re.compile(r"[’']")

UNDERSCORE_RE = re.compile(r"_+")

def normalize_utt(s: str, strip_punct: bool) -> str:
    #Remove bracketed/angled/curly/parenthesized material
    s = BRACKET_CLEAN_RE.sub("", s)

    #remove @tags
    s = AT_TAG_RE.sub("", s)
    
    #remove timestamps
    s = TIME_CODE_RE.sub("", s)

    #remove untranscribed tokens
    s = UNTRANSCRIBED_RE.sub("", s)

    #s = HESITATION_RE.sub("", s)

    #s = HANGING_Q_RE.sub("", s)

    #to remove apostrophes when desired (english)
    s = APOSTROPHE_RE.sub("", s)

    s

    #Normalize whitespace
    s = re.sub(r"\s+", " ", s).strip()
    if strip_punct:
        s = PUNCT_RE.sub(" ", s)
        s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_chat_text(chat_text: str, *, include_dep: str | None, latin_only: bool, latin_threshold: float, strip_punct: bool,):
    """
    Extract CDS utterances from a single CHAT transcript
    Returns a list of normalized utterance strings
    """
    out_lines = []
    last_speaker = None
    dep_pat = dep_re(include_dep) if include_dep else None

    for raw in chat_text.splitlines():
        line = raw.strip()

        #Main speaker tier: *XXX:
        m = SPEAKER_RE.match(line)
        if m:
            spk, utt = m.group(1), m.group(2)
            last_speaker = spk

            #Exclude child speaker
            if spk.upper().startswith("CHI"):
                continue

            utt = normalize_utt(utt, strip_punct)
            utt = utt.lower()
            if not utt:
                continue
            if (not latin_only) or looks_latin(utt, latin_threshold):
                out_lines.append(utt)
            continue

        #Dependent tier (e.g. %eng) for last non-CHI speaker
        if dep_pat and last_speaker and not last_speaker.upper().startswith("CHI"):
            m2 = dep_pat.match(line)
            if m2:
                t = normalize_utt(m2.group(1), strip_punct)
                t = t.lower()
                if t and ((not latin_only) or looks_latin(t, latin_threshold)):
                    out_lines.append(t)

    return out_lines


def iter_local_cha(root_dir: str, *, filter_path: str | None = None):
    """
    yield (name, text) for each .cha file.
    looks inside path and .zip files

    - root_dir: path to a directory containing downloaded CHILDES transcripts.
    - filter_path: optional substring to restrict which files to include
    """
    root_dir = os.path.abspath(root_dir)

    for dirpath, _, filenames in os.walk(root_dir):
        for name in filenames:
            lower = name.lower()
            full_path = os.path.join(dirpath, name)
            relpath = os.path.relpath(full_path, root_dir)

            #Optional path filter
            if filter_path:
                if filter_path.strip(os.sep).lower() not in relpath.lower():
                    continue

            #Plain .cha file on disk
            if lower.endswith(".cha"):
                try:
                    with open(full_path, encoding="utf-8", errors="replace") as f:
                        yield relpath, f.read()
                except OSError:
                    continue

            #ZIP archive containing .cha files
            elif lower.endswith(".zip"):
                try:
                    with zipfile.ZipFile(full_path, "r") as zf:
                        for member in zf.namelist():
                            if not member.lower().endswith(".cha"):
                                continue
                            if filter_path:
                                if filter_path.strip("/").lower() not in member.lower():
                                    continue
                            try:
                                with zf.open(member) as fh:
                                    data = fh.read()
                                    text = data.decode("utf-8", errors="replace")
                            except Exception:
                                continue
                            #label as "zipfile:member" for logging/debug
                            yield f"{relpath}:{member}", text
                except zipfile.BadZipFile:
                    continue


def main():
    ap = argparse.ArgumentParser(
        description=(
            "Collect CHILDES corpus from local files into one TXT "
            "(child-directed speech only: all speaker tiers except *CHI)."
        )
    )
    ap.add_argument("--root", required=True, help="Root directory with .cha/.zip")
    ap.add_argument("--out", default="childes_corpus.txt", help="Output TXT path.")
    ap.add_argument("--include-dep", default=None, help="Dependent tier to include (e.g., %%eng).")
    ap.add_argument("--latin-only", action="store_true", help="Keep only lines that look Latin script.")
    ap.add_argument("--latin-threshold", type=float, default=0.85, help="Latin ratio threshold (0–1).")
    ap.add_argument("--strip-punct", action="store_true", help="Remove punctuation (output is tokens/words only).")
    ap.add_argument("--filter-path", default=None, help="Optional subpath filter for large trees.")
    args = ap.parse_args()

    total_lines = 0
    with open(args.out, "w", encoding="utf-8") as out_f:
        for name, chat in iter_local_cha(args.root, filter_path=args.filter_path):
            #name is just for debugging; you could print it if desired
            #print(f"Processing file: {name}")
            lines = parse_chat_text(
                chat,
                include_dep=args.include_dep,
                latin_only=args.latin_only,
                latin_threshold=args.latin_threshold,
                strip_punct=args.strip_punct,
            )
            #print(f"Extracted {len(lines)} utterances")
            for line in lines:
                out_f.write(line + "\n")
            total_lines += len(lines)

    print(
        f"Done. Processed root={args.root!r}. Wrote {total_lines} lines to {args.out!r}."
    )

if __name__ == "__main__":
    main()

