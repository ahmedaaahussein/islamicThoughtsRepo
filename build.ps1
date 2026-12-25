# Builds the full books, family booklets, one-pagers, standalone guides, and share images into .\pdf
# Needs XeLaTeX (MiKTeX or TeX Live) with the Amiri, Amiri Quran and TeX Gyre Pagella fonts,
# and Python with PyMuPDF for the share images.
$ErrorActionPreference = 'Stop'
$root         = $PSScriptRoot
$src          = Join-Path $root 'notes\2026-11_threeNotebookPages'
$hujSrc       = Join-Path $root 'notes\2026-12_surahAlHujurat'
$out          = Join-Path $root 'pdf'
$onePagersDir = Join-Path $out 'onePagers'
$guidesDir    = Join-Path $out 'guides'
$shareDir     = Join-Path $out 'share'

New-Item -ItemType Directory -Force $onePagersDir, $guidesDir, $shareDir | Out-Null

function Invoke-XeLaTeX {
    param(
        [Parameter(Mandatory)][string]$JobName,
        [Parameter(Mandatory)][string[]]$XeArgs,
        [Parameter(Mandatory)][int]$Passes
    )
    $logFile = "$JobName.log"
    for ($pass = 1; $pass -le $Passes; $pass++) {
        # MiKTeX may print harmless font/update notices on stderr; check $LASTEXITCODE explicitly.
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & xelatex -interaction=nonstopmode @XeArgs *> $null
        $code = $LASTEXITCODE
        $ErrorActionPreference = $prevPref
        if ($code -ne 0) {
            Write-Host "ERROR: XeLaTeX failed for $JobName on pass $pass/$Passes (exit code $code)." -ForegroundColor Red
            if (Test-Path $logFile) {
                Write-Host "--- Last 40 lines of $logFile ---" -ForegroundColor Yellow
                Get-Content -Encoding UTF8 $logFile -Tail 40 | ForEach-Object { Write-Host $_ }
            }
            throw "XeLaTeX failed for $JobName (exit code $code)"
        }
    }

    if (-not (Test-Path "$JobName.pdf")) {
        throw "Expected PDF was not produced: $JobName.pdf"
    }
    if (-not (Test-Path $logFile)) {
        throw "Expected XeLaTeX log was not produced: $logFile"
    }

    $logLines    = Get-Content -Encoding UTF8 $logFile
    $fatalErrors = @($logLines | Where-Object { $_ -match '^! ' })
    $badWarnings = @($logLines | Where-Object { $_ -match 'LaTeX Warning:.*(Reference|Citation)' -or $_ -match 'There were undefined references' -or $_ -match 'Label\(s\) may have changed' })
    $bigOverfull = @()
    foreach ($line in $logLines) {
        if ($line -match 'Overfull \\hbox \(([0-9.]+)pt too wide\)') {
            if ([double]$Matches[1] -gt 5.0) {
                $bigOverfull += $line
            }
        }
    }
    if ($fatalErrors.Count -gt 0 -or $badWarnings.Count -gt 0 -or $bigOverfull.Count -gt 0) {
        Write-Host "ERROR: XeLaTeX log audit failed for ${JobName}:" -ForegroundColor Red
        $fatalErrors | ForEach-Object { Write-Host "  [FATAL] $_" -ForegroundColor Red }
        $badWarnings | ForEach-Object { Write-Host "  [WARN]  $_" -ForegroundColor Yellow }
        $bigOverfull | ForEach-Object { Write-Host "  [OVERFULL >5pt] $_" -ForegroundColor Yellow }
        throw "XeLaTeX log audit failed for $JobName"
    }
}

Push-Location $src
try {
    # Remove stale aux/toc files so references are built cleanly from scratch
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue

    foreach ($job in @(@('threeNotebookPages', 'islamicThoughts_ar'), @('threeNotebookPages_en', 'islamicThoughts_en'))) {
        Invoke-XeLaTeX -JobName $job[0] -XeArgs @("$($job[0]).tex") -Passes 3
        Copy-Item "$($job[0]).pdf" (Join-Path $out "$($job[1]).pdf") -Force
    }
    foreach ($l in 'ar', 'en') {
        $job = "familyStories_$l"
        Invoke-XeLaTeX -JobName $job -XeArgs @("-jobname=$job", "\def\lang{$l}\input{familyStories}") -Passes 2
        Copy-Item "$job.pdf" (Join-Path $out "$job.pdf") -Force
    }
    $names = @{ 1 = 'threefoldWealth'; 2 = 'plantingTheSeedling'; 3 = 'creationOfIsa'; 4 = 'whySuratAlNaml' }
    foreach ($t in 1..4) {
        foreach ($l in 'ar', 'en') {
            $job = "onePager$t`_$l"
            # Two passes: the header bar uses "remember picture"
            Invoke-XeLaTeX -JobName $job -XeArgs @("-jobname=$job", "\def\lang{$l}\def\topic{$t}\input{onePager}") -Passes 2
            Copy-Item "$job.pdf" (Join-Path $onePagersDir "$t`_$($names[$t])_$l.pdf") -Force
        }
    }
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue
} finally { Pop-Location }

Push-Location $hujSrc
try {
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue
    foreach ($l in 'ar', 'en') {
        $job = "surahAlHujurat_$l"
        # Two passes: the header bar uses "remember picture"
        Invoke-XeLaTeX -JobName $job -XeArgs @("-jobname=$job", "\def\lang{$l}\input{surahAlHujurat}") -Passes 2
        Copy-Item "$job.pdf" (Join-Path $guidesDir "surahAlHujurat_$l.pdf") -Force
    }
    Remove-Item *.aux, *.log, *.out, *.toc, *.pdf -ErrorAction SilentlyContinue
} finally { Pop-Location }

# Render share images (PNG, 170 DPI) for all one-pagers and standalone guides in a single Python call
$renderScript = @'
import glob
import os
import sys
import pymupdf

out_dir = sys.argv[1]
share_dir = os.path.join(out_dir, "share")
jobs = []
for pdf_path in sorted(glob.glob(os.path.join(out_dir, "onePagers", "*.pdf"))):
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    jobs.append((pdf_path, os.path.join(share_dir, f"{stem}.png")))
for pdf_path in sorted(glob.glob(os.path.join(out_dir, "guides", "*.pdf"))):
    stem = os.path.splitext(os.path.basename(pdf_path))[0]
    jobs.append((pdf_path, os.path.join(share_dir, f"guide_{stem}.png")))

if not jobs:
    sys.exit("No one-pager or guide PDFs found to render.")

for pdf_path, png_path in jobs:
    with pymupdf.open(pdf_path) as doc:
        doc[0].get_pixmap(dpi=170).save(png_path)

print(f"Rendered {len(jobs)} share PNGs into {share_dir}")
'@

$renderScript | & python -B - $out
if ($LASTEXITCODE -ne 0) {
    throw "Share PNG rendering failed (exit code $LASTEXITCODE)"
}

Write-Host "PDFs and share images written to $out"
