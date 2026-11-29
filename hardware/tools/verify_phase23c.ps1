$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$k = 'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
$v = 'hardware/validation/phase23c'
& $k sch export netlist -o "$v/production.net" hardware/popcalc.kicad_sch
if ($LASTEXITCODE) { throw 'Production netlist failed' }
& $k sch erc --format json -o "$v/production-erc.json" hardware/popcalc.kicad_sch
if ($LASTEXITCODE) { throw 'Production ERC failed' }
& $k sch export netlist -o "$v/review.net" hardware/rev1/proposals/phase23b/photo-flash-review.kicad_sch
if ($LASTEXITCODE) { throw 'Review netlist failed' }
& $k sch erc --format json -o "$v/review-erc.json" hardware/rev1/proposals/phase23b/photo-flash-review.kicad_sch
if ($LASTEXITCODE) { throw 'Review ERC failed' }
python hardware/tools/audit_phase23c.py
if ($LASTEXITCODE) { throw 'Read-only audit failed' }
