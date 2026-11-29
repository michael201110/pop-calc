$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$k = 'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin'
$v = 'hardware/validation/phase23b'
& "$k/kicad-cli.exe" sch export netlist -o "$v/final.net" hardware/popcalc.kicad_sch
if ($LASTEXITCODE) { throw 'Production netlist export failed' }
& "$k/kicad-cli.exe" sch erc --format json -o "$v/production-erc.json" hardware/popcalc.kicad_sch
if ($LASTEXITCODE) { throw 'Production ERC invocation failed' }
& "$k/kicad-cli.exe" sch export netlist -o "$v/review.net" hardware/rev1/proposals/phase23b/photo-flash-review.kicad_sch
if ($LASTEXITCODE) { throw 'Review netlist export failed' }
& "$k/kicad-cli.exe" sch erc --format json -o "$v/review-erc.json" hardware/rev1/proposals/phase23b/photo-flash-review.kicad_sch
if ($LASTEXITCODE) { throw 'Review ERC invocation failed' }
& "$k/python.exe" hardware/tools/phase23b_native.py
if ($LASTEXITCODE) { throw 'Native audit failed' }
python hardware/tools/audit_phase23b.py
if ($LASTEXITCODE) { throw 'Electrical/preservation audit failed' }
