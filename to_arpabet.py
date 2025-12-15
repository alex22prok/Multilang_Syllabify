import sys
import re
from pathlib import Path


KEEP_STRESS = True       #If False, will strip stress digits from ARPAbet symbols (AH0 -> AH)
UNK_SYMBOL = ""     #token used when word not found in CMUdict
USE_FIRST_VARIANT_ONLY = True

#token regex
#keep letters, and internal apostrophes and hyphens
WORD_TOKEN_RE = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")

def load_cmudict(cmupath: str):
    """
    Load CMUdict into a mapping: word_upper -> list of phone-strings.
    We strip comment lines (starting with ; or ;;; or #in some files).
    Also strip the variant marker like WORD(1) -> WORD
    """
    d = {}
    with open(cmupath, "r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            #skip comment lines that begin with ; or ";;;" used in header
            if line.startswith(";;;") or line.startswith(";;") or line.startswith("#"):
                continue
            #valid entry like: ABOUT  AH0 B AW1 T
            #but some lines include punctuation words like !EXCLAMATION-POINT
            parts = line.split()
            if len(parts) < 2:
                continue
            #first item is the orthographic token, rest are phones
            orth = parts[0]
            phones = " ".join(parts[1:])
            #remove variant numbers like WORD(1) or WORD(2) -> WORD
            m = re.match(r"^(.+?)\(\d+\)$", orth)
            if m:
                orth_base = m.group(1)
            else:
                orth_base = orth
            d.setdefault(orth_base.upper(), []).append(phones)
    return d

def normalize_token(token: str):
    """
    Normalize token for lookup:
    - strip leading/trailing punctuation except internal apostrophes/hyphens
    - convert to uppercase for CMU lookup
    """
    #strip non-letter/apostrophe/hyphen from ends
    token = token.strip()
    token = re.sub(r"^[^A-Za-z0-9']+", "", token)
    token = re.sub(r"[^A-Za-z0-9']+$", "", token)
    #collapse if empty
    if token == "":
        return ""
    return token.upper()

def strip_stress(arpabet_phone_sequence: str):
    #remove digits 0/1/2 after vowel symbols (AH0 -> AH)
    return re.sub(r"\d", "", arpabet_phone_sequence)

def token_to_arpabet(token: str, cmu: dict):
    """
    Convert one token to ARPAbet string (space separated phones).
    Tries several fallback heuristics:
     - exact match
     - remove possessive ending "'S"
     - try uppercase and hyphen splits
    Returns None if not found.
    """
    if not token:
        return None

    norm = normalize_token(token)
    if not norm:
        return None

    #direct lookup
    if norm in cmu:
        phones = cmu[norm][0] if USE_FIRST_VARIANT_ONLY else " | ".join(cmu[norm])
        return phones

    #try removing trailing 'S or 's (possessive or contractions)
    if norm.endswith("'S"):
        base = norm[:-2]
        if base in cmu:
            return cmu[base][0]

    #try splitting on hyphen (e.g., "MAMMA-D" -> try MAMMA then D)
    if "-" in norm:
        parts = [p for p in norm.split("-") if p]
        arp_parts = []
        for p in parts:
            if p in cmu:
                arp_parts.append(cmu[p][0])
            else:
                arp_parts.append(None)
        if all(arp_parts):
            return " ".join(arp_parts)

    #try stripping leading apostrophe (e.g., 'bout)
    if norm.startswith("'") and norm[1:] in cmu:
        return cmu[norm[1:]][0]

    #not found
    return None

def convert_file(inpath: str, outpath: str, cmupath: str):
    cmu = load_cmudict(cmupath)
    with open(inpath, "r", encoding="utf-8", errors="ignore") as inf, open(outpath, "w", encoding="utf-8") as outf:
        for line in inf:
            original = line.rstrip("\n")
            #find candidate tokens (keeps contractions like don't, children's -> DON'T, CHILDREN'S)
            #fallback: split on whitespace and preserve tokens
            #raw_tokens = re.findall(r"[A-Za-z']+|\S", line)
            words = WORD_TOKEN_RE.findall(original)
            #produce arpabet tokens
            arp_word_seqs = []
            for w in words:
                #ignore pure punctuation tokens (but you could map them if your cmudict includes them)
                arp = token_to_arpabet(w, cmu)
                if arp is None:
                    arp_out = UNK_SYMBOL
                else:
                    arp_out = arp if KEEP_STRESS else strip_stress(arp)
                arp_word_seqs.append(arp_out)
            #join tokens preserving a readable format; you can change to any format you prefer
            if arp_word_seqs:
                outf_line = " . ".join(arp_word_seqs)
            else:
                outf_line = ""
            outf.write(f"{original}\t{outf_line}\n")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python childes_to_arpabet.py input.txt output.txt /path/to/cmudict-0.7b.txt")
        sys.exit(1)
    inpath = sys.argv[1]
    outpath = sys.argv[2]
    cmupath = sys.argv[3]
    #sanity checks
    if not Path(inpath).exists():
        print("Input file not found:", inpath); sys.exit(1)
    if not Path(cmupath).exists():
        print("CMUdict file not found:", cmupath); sys.exit(1)
    print(f"Loading CMUdict from {cmupath} ...")
    convert_file(inpath, outpath, cmupath)
    print("Done. Output written to", outpath)