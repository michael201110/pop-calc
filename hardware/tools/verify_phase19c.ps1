$ErrorActionPreference = 'Stop'
$nativeBin = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli = Join-Path $nativeBin 'kicad-cli.exe'
$out = 'hardware/validation/phase19c'
function Invoke-Checked([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed with exit code $LASTEXITCODE" }
}
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$out/final.net",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$out/erc-final.json",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$out/pcb-drc.json",'hardware/popcalc.kicad_pcb')
Invoke-Checked 'python' @('hardware/tools/phase19c_index.py')
Invoke-Checked (Join-Path $nativeBin 'python.exe') @('hardware/tools/audit_footprints.py','hardware/rev1/connectivity.json',"$out/footprint-pad-audit.csv")
Invoke-Checked 'python' @('hardware/tools/check_netlist.py',"$out/final.net","$out/netlist-audit.json")
Invoke-Checked $cli @('pcb','drc','--format','json','--output',"$out/rnm15-fixture-drc.json","$out/rnm15-fixture.kicad_pcb")
Invoke-Checked 'python' @('hardware/tools/audit_phase19c.py')
# Open warnings/parity and the fixture's two0.15mm clearance conflicts stay visible.
# After schematic edits refresh the separate diagnostic snapshots before this audit.
