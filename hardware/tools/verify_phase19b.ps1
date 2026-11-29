$ErrorActionPreference = 'Stop'
# Run from the repository root. This verifies sources; it never writes the PCB.
$kicadBin = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli = Join-Path $kicadBin 'kicad-cli.exe'
$nativePython = Join-Path $kicadBin 'python.exe'
$out = 'hardware/validation/phase19b'
function Invoke-Checked([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed with exit code $LASTEXITCODE" }
}
Invoke-Checked $cli @('version')
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$out/final.net",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$out/erc-final.json",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','export','svg','--output',"$out/svg/",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$out/pcb-drc.json",'hardware/popcalc.kicad_pcb')
Invoke-Checked 'python' @('hardware/tools/check_netlist.py',"$out/final.net","$out/regression.json")
Invoke-Checked 'python' @('hardware/tools/audit_phase19b.py')
Invoke-Checked $nativePython @('hardware/tools/audit_footprints.py','hardware/rev1/connectivity.json',"$out/footprint-pad-audit.csv")
Invoke-Checked $cli @('pcb','drc','--format','json','--output',"$out/footprint-fixture-drc.json","$out/footprint-fixture.kicad_pcb")
# Exit zero means commands executed. Open findings are asserted/reported, not hidden.
