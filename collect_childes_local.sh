#English Brown corpus, adult speech only, Latin-only, strip punctuation
python collect_childes_local.py \
  --root ~\syllabify\zips \
  --filter-path Brown \
  --out brown_adult.txt \
  --latin-only \
  --strip-punct

#Protassova, including %eng tier, filtered to that subfolder name
python collect_childes_local.py \
  --root ~\syllabify\zips \
  --filter-path Protassova \
  --include-dep %eng \
  --latin-only \
  --strip-punct \
  --out protassova_adult_eng.txt

#for powershell, use ` instead of \

