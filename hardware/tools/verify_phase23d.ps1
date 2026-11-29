$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '../..')
$k='C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin'
$v='hardware/validation/phase23d'
& "$k/kicad-cli.exe" sch export netlist -o "$v/production.net" hardware/popcalc.kicad_sch
if ($LASTEXITCODE) { throw 'Production netlist failed' }
& "$k/kicad-cli.exe" sch erc --format json -o "$v/production-erc.json" hardware/popcalc.kicad_sch
if ($LASTEXITCODE) { throw 'Production ERC failed' }
& "$k/kicad-cli.exe" sch erc --format json -o "$v/flash-erc.json" hardware/rev1/proposals/phase23b/photo-flash-review.kicad_sch
if ($LASTEXITCODE) { throw 'Flash ERC failed' }
& "$k/kicad-cli.exe" sch erc --format json -o "$v/display-erc.json" hardware/rev1/proposals/phase23d/display-review.kicad_sch
if ($LASTEXITCODE) { throw 'Display ERC failed' }
& "$k/kicad-cli.exe" sch export netlist -o "$v/display.net" hardware/rev1/proposals/phase23d/display-review.kicad_sch
if ($LASTEXITCODE) { throw 'Display netlist failed' }
& "$k/python.exe" hardware/tools/phase23d_native.py
if ($LASTEXITCODE) { throw 'Native audit failed' }
& .tools/zig/zig.exe c++ -std=c++17 -O1 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all firmware/diagnostics/flash23d/tests/policy_test.cpp -o "$v/policy_test.exe"
if ($LASTEXITCODE) { throw 'Host policy compilation failed' }
$result = & "$v/policy_test.exe"
if ($LASTEXITCODE) { throw 'Host policy test failed' }
$result | Set-Content "$v/host-policy.log"
$result
python hardware/tools/audit_phase23d.py
if ($LASTEXITCODE) { throw 'Final audit failed' }
