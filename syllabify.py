import sys
import argparse
import unicodedata

#Defaults (can be overridden by files)
DEFAULT_VOWELS = {'a','e','i','o','u','A','E','I','O','U'}
DEFAULT_DIPHTHVOWELS = set()
DEFAULT_DIPHTHONGS = set()
DEFAULT_FSILENTS = set()


def read_vowel_file(filename):
    with open(filename,'r', encoding="utf-8") as f:
        return {line.strip() for line in f } #if line.stript()

def nfc(s: str) -> str:
    """Normalize to NFC for robust Unicode comparison."""
    return unicodedata.normalize("NFC", s)

def read_vowel_file(filename, encoding="utf-8"):
    chars = set()
    with open(filename, 'r', encoding=encoding) as f:
        for line in f:
            line = line.strip() 
            if not line:
                continue
            #each line is one unit
            chars.add(nfc(line))
    return chars

def find_nuclei(word, vowels=DEFAULT_VOWELS, diphthvowels=DEFAULT_DIPHTHVOWELS, diphthongs=DEFAULT_DIPHTHONGS, finalsilents=DEFAULT_FSILENTS):
    syllindices = [0]*len(word)
    #mark vowels as nuclei
    for i, char in enumerate(word):
        if char in vowels or char in diphthvowels:
            syllindices[i] = -1
    #number the nuclei
    nucnum = 1
    for i, index in enumerate(syllindices):
        if index == -1:
            #in conjunction with diphthvowels, handles many diphthongs 
            if i > 0 and syllindices[i-1] != 0:
                if word[i] in diphthvowels or word[i-1] in diphthvowels or word[i-1:i+1] in diphthongs:
                    nucnum = nucnum-1
            syllindices[i] = nucnum
            nucnum += 1
    #deal with final silent vowels. If not in a diphthong, shouldn't be part of a nucleus
    if word[-1] in finalsilents and len(word) > 1 and word[-2] not in diphthvowels and word[-1] not in diphthvowels:
        syllindices[-1] = 0
    return syllindices


def segment_cluster(cluster, onsets, codas):
    for split in range(len(cluster)):
        coda = cluster[:split]
        onset = cluster[split:]
        # if we can split it into attested coda and onset, favoring longer onsets
        if (not coda or coda in codas) and (not onset or onset in onsets):
            return split
    #default by splitting the cluster in half
    return int(len(cluster)/2)


def syllabify(word, vowels=DEFAULT_VOWELS, diphthvowels=DEFAULT_DIPHTHVOWELS, diphthongs=DEFAULT_DIPHTHONGS, onsets=set(), codas=set(), finalsilents=set()):
    if not word:
        return [""]
    syllindices = find_nuclei(word, vowels, diphthvowels, diphthongs, finalsilents)
    nucindices = [i for i,syllnum in enumerate(syllindices) if syllnum > 0]
    #degenerate case with no nuclei
    if not nucindices:
        return [word]
    #for each gap between nuclei, figure out how to split into coda and onset
    for i, nucindex in enumerate(nucindices):
        if i > 0:
            #mark the onset start index
            #relativeonsetindex = segment_cluster(word[nucindices[i-1]+1:nucindex],onsets,codas)
            #syllindices[nucindices[i-1]+relativeonsetindex+1] = syllindices[nucindex]
            cluster = word[nucindices[i-1] + 1 : nucindex]
            split = segment_cluster(cluster, onsets, codas)
            onset_start = nucindices[i-1] + 1 + split
            syllindices[onset_start] = syllindices[nucindex]  
    #segment the word onset to onset
    syllindices[0] = 1
    maxsyll = syllindices[nucindices[-1]]
    syllindices.append(maxsyll+1)
    '''
    for i in range(1,maxsyll+1):
        print i, maxsyll
        print word[syllindices.index(i):syllindices.index(i+1)], syllindices.index(i),syllindices.index(i+1)
    '''
    return [word[syllindices.index(i):syllindices.index(i+1)] for i in range(1, maxsyll + 1)]

'''
def syllabify_textfile(textfile, vowels, diphthvowels, diphthongs, onsets, codas):
    with open(textfile, 'r') as f:
        lines = []
        for line in f:
            words = []
            for word in line.strip().split(" "):
                if word.split():
                    words.append(word.strip())
            lines.append([syllabify(word, vowels, diphthvowels, diphthongs, onsets, codas) for word in words])
        return lines
'''

def syllabify_textfile(textfile, vowels, diphthvowels, diphthongs,
                       onsets, codas, finalsilents=DEFAULT_FSILENTS, encoding="utf-8"):
    #Input: corpus text file
    #Output: nested list [ [ [syl1,syl2,...] (word1), [ ... ] (word2), ... ] (line1), ... ]

    lines_out = []
    with open(textfile, 'r', encoding='utf-8') as f:
        for line in f:
            line = nfc(line)
            raw_words = line.strip().split()
            words = [w.strip() for w in raw_words if w.strip()]
            syllabified_line = [
                syllabify(w, vowels, diphthvowels, diphthongs, onsets, codas, finalsilents)
                for w in words
            ]
            lines_out.append(syllabified_line)
    return lines_out

'''
def train_clusters(textfile, vowels, diphthvowels, diphthongs=set()):
    onsets = set()
    codas = set()
    with open(textfile, 'r') as f:
        words = []
        for word in f:
            if word.split():
                words.append(word.strip())
    for word in words:
        nucindices = find_nuclei(word,vowels,diphthvowels, finalsilents=set())
        #skip if cannot be syllabified
        if max(nucindices) == 0:
            continue
#        print nucindices, word, word[:nucindices.index(1)], word[nucindices.index(max(nucindices))+1:]
        onsets.add(word[:nucindices.index(1)])
        codas.add(word[nucindices.index(max(nucindices))+1:])
    return onsets, codas
'''

def train_clusters(textfile, vowels, diphthvowels, diphthongs=DEFAULT_DIPHTHONGS, finalsilents=DEFAULT_FSILENTS, encoding="utf-8"):

    #Estimate possible onset and coda clusters from text file.
    #Here we treat all words in the text (whitespace-separated) as training data.
    onsets = set()
    codas = set()

    with open(textfile, 'r', encoding="utf-8") as f:
        for line in f:
            line = nfc(line)
            for word in line.strip().split():
                word = word.strip()
                if not word:
                    continue
                nucindices = find_nuclei(word, vowels, diphthvowels, diphthongs, finalsilents)
                if max(nucindices) == 0:
                    #cannot be syllabified (no nuclei) → skip
                    continue
                first_nuc = nucindices.index(1)
                last_nuc = nucindices.index(max(nucindices))
                onsets.add(word[:first_nuc]) #onset before first nucleus
                codas.add(word[last_nuc+1:]) #coda after last nucleus

    return onsets, codas


def write_output(syllabifiedlines, outputfile, delim):
    with open(outputfile, 'w', encoding="utf-8") as f:
        for line in syllabifiedlines:
            words = []
            for word in line:
                words.append(delim.join(word)) 
            f.write(" ".join(words))
            if words:
                f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description = "Syllabify words in unicode text file, one word per line")
    parser.add_argument("textfile", help="input text file, one word per line")
    parser.add_argument("outputfile", help="output text file, one word per line, syllables separated by spaces", nargs="?")

    parser.add_argument('-v','--vowelfile', help="list of orthographic vowels, one per line", type=str)
    parser.add_argument('-d','--diphthongingvowelfile', help="list of vowels that tend to occur in diphthongs, one per line", type=str)
    parser.add_argument('-p','--diphthongfile', help="list of diphthongs, one per line", type=str)
    parser.add_argument('-o','--onsetfile', help="list of permitted onsets. Can be overwridden by trainclusters", type=str)
    parser.add_argument('-c','--codafile', help="list of permitted codas. Can be overwridden by trainclusters", type=str)
    parser.add_argument('-t','--trainclusters', help="learn potential onset and coda clusters from the data", action="store_true")
    parser.add_argument('--delim', help="delimiter (default: [space])",default=" ")
    parser.add_argument('--encoding', default='utf-8', help="Text encoding for input and config files (default: utf-8; e.g. 'cp1252').")
    
    args = parser.parse_args()

    vowels = DEFAULT_VOWELS
    diphthvowels = DEFAULT_DIPHTHVOWELS
    diphthongs = DEFAULT_DIPHTHONGS
    onsets = set()
    codas = set()
    finalsilents = DEFAULT_FSILENTS
    enc = args.encoding

    if args.vowelfile:
        vowels = read_vowel_file(args.vowelfile, encoding=enc)
    if args.diphthongingvowelfile:
        diphthvowels = read_vowel_file(args.diphthongingvowelfile, encoding=enc)
    if args.diphthongfile:
        diphthongs = read_vowel_file(args.diphthongfile, encoding=enc)
    if args.onsetfile:
        onsets = read_vowel_file(args.onsetfile, encoding=enc)
    if args.codafile:
        codas = read_vowel_file(args.codafile, encoding=enc)
    
    if args.trainclusters:
        print("Training Onsets...")
        onsets, codas = train_clusters(args.textfile, vowels, diphthvowels, diphthongs, finalsilents, encoding=enc)
    
    print("\nSyllabifying...")
    syllabifiedlines = syllabify_textfile(args.textfile, vowels, diphthvowels, diphthongs, onsets, codas, finalsilents, encoding=enc)

    if args.outputfile:
        write_output(syllabifiedlines, args.outputfile, args.delim)
    else:
        for syllabifiedwords in syllabifiedlines:
            for word in syllabifiedwords:
                print(" ".join(word))
            print()
