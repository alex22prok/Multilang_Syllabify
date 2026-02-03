import sys
from pathlib import Path

ROOT = r"C:\Users\alex2\Code Projects\Kodner Research"

sys.path.insert(0, str(Path(ROOT, "epitran")))
sys.path.insert(0, str(Path(ROOT, "panphon")))
from epitran import Epitran
import panphon
import re

#path insert business was an attempt at using locally downloaded versions
#NOT TO BE KEPT


def main():
    #argument handling
    if len(sys.argv) != 3:
        print("Usage: python toIPA.py INPUT_FILE OUTPUT_FILE")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    if not input_path.exists():
        print(f"Error: input file does not exist: {input_path}")
        sys.exit(1)

    #initialize Epitran
    epi = Epitran("deu-Latn")

    #tokenizer: words or single non-space characters
    word_re = re.compile(r"\w+|\S", re.UNICODE)

    def ipa_line(line):
        tokens = word_re.findall(line)
        out = []
        for tok in tokens:
            if tok.isalpha():
                out.append(epi.transliterate(tok))
            else:
                out.append(tok)
        return "".join(out)

    #process file
    with input_path.open(encoding="utf-8") as fin, \
         output_path.open("w", encoding="utf-8") as fout:

        for line in fin:
            fout.write(ipa_line(line.rstrip()) + "\n")

    print(f"IPA conversion: {output_path}")


if __name__ == "__main__":
    main()