python .\collect_childes_local.py `
  --root "C:\Users\Prok\Code Projects\Kodner Research\syllabify\zips" `
  --filter-path Protassova `
  --include-dep "%eng" `
  --latin-only `
  --strip-punct `
  --out protassova_raw.txt


python .\collect_childes_local.py `
  --root "C:\Users\Prok\Code Projects\Kodner Research\syllabify\zips" `
  --filter-path Hess `
  --latin-only `
  --strip-punct `
  --out raw\hess_raw.txt

#for powershell, use ` instead of \ for new lines
#on windows use \ instead of / in paths
