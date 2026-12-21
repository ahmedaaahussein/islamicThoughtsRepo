# Builds the full books, the one-pagers and their share images into .\pdf
# Needs XeLaTeX (MiKTeX or TeX Live) with the Amiri, Amiri Quran and TeX Gyre Pagella fonts,
# and Python with PyMuPDF for the share images.
# 'Continue': MiKTeX prints harmless notices on stderr; a failed build still shows up as a missing PDF in Copy-Item.
$ErrorActionPreference = 'Continue'
$root = $PSScriptRoot
$src  = Join-Path $root 'notes\2026-11_threeNotebookPages'
$out  = Join-Path $root 'pdf'
New-Item -ItemType Directory -Force (Join-Path $out 'onePagers'), (Join-Path $out 'share') | Out-Null
Push-Location $src
try {
    # old .aux/.toc files would otherwise feed stale references into the build
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue

    foreach ($job in @(@('threeNotebookPages', 'islamicThoughts_ar'), @('threeNotebookPages_en', 'islamicThoughts_en'))) {
        1..3 | ForEach-Object { xelatex -interaction=nonstopmode "$($job[0]).tex" | Out-Null }
        Copy-Item "$($job[0]).pdf" (Join-Path $out "$($job[1]).pdf") -Force
    }
    foreach ($l in 'ar', 'en') {
        $job = "familyStories_$l"
        1..2 | ForEach-Object { xelatex -interaction=nonstopmode "-jobname=$job" "\def\lang{$l}\input{familyStories}" | Out-Null }
        Copy-Item "$job.pdf" (Join-Path $out "$job.pdf") -Force
    }
    $names = @{ 1 = 'threefoldWealth'; 2 = 'plantingTheSeedling'; 3 = 'creationOfIsa'; 4 = 'whySuratAlNaml' }
    foreach ($t in 1..4) {
        foreach ($l in 'ar', 'en') {
            $job = "onePager$t`_$l"
            # twice: the header bar uses "remember picture"
            1..2 | ForEach-Object { xelatex -interaction=nonstopmode "-jobname=$job" "\def\lang{$l}\def\topic{$t}\input{onePager}" | Out-Null }
            Copy-Item "$job.pdf" (Join-Path $out "onePagers\$t`_$($names[$t])_$l.pdf") -Force
        }
    }
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue
} finally { Pop-Location }

$hujSrc = Join-Path $root 'notes\2026-12_surahAlHujurat'
Push-Location $hujSrc
try {
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue
    foreach ($l in 'ar', 'en') {
        $job = "surahAlHujurat_$l"
        # twice: the header bar uses "remember picture"
        1..2 | ForEach-Object { xelatex -interaction=nonstopmode "-jobname=$job" "\def\lang{$l}\input{surahAlHujurat}" | Out-Null }
        Copy-Item "$job.pdf" (Join-Path $out "onePagers\4_surahAlHujurat_$l.pdf") -Force
    }
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue
} finally { Pop-Location }

# share images (PNG) of the one-pagers, for WhatsApp / social media
Get-ChildItem (Join-Path $out 'onePagers\*.pdf') | ForEach-Object {
    python -c "import pymupdf,sys; d=pymupdf.open(sys.argv[1]); d[0].get_pixmap(dpi=170).save(sys.argv[2])" $_.FullName (Join-Path $out ('share\' + $_.BaseName + '.png'))
}
Write-Host "PDFs written to $out"
