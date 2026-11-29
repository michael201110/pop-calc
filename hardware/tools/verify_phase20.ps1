$ErrorActionPreference = 'Stop'
$native = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli = Join-Path $native 'kicad-cli.exe'
$v = 'hardware/validation/phase20'
function Invoke-Checked([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed: $LASTEXITCODE" }
}
# Does not rerun the annotation migration, old phase generators or edit the PCB.
Invoke-Checked 'python' @('hardware/tools/phase20_contracts.py')
Invoke-Checked 'python' @('hardware/tools/test_phase20_journal.py')
Invoke-Checked 'python' @('hardware/tools/phase20_update_tracker.py')
Invoke-Checked 'python' @('hardware/tools/prepare_phase20_validation.py')
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/final.net",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/erc-final.json",'hardware/popcalc.kicad_sch')
foreach ($mode in @('before','final')) {
    Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/erc-expanded-$mode.json","$v/expanded-$mode/popcalc.kicad_sch")
}
Invoke-Checked $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$v/pcb-drc.json",'hardware/popcalc.kicad_pcb')
Invoke-Checked (Join-Path $native 'python.exe') @('hardware/tools/audit_footprints.py','hardware/rev1/connectivity.json',"$v/footprint-pad-audit.csv")
Invoke-Checked 'python' @('hardware/tools/check_netlist.py',"$v/final.net","$v/netlist-audit.json")
Invoke-Checked $cli @('sch','export','pdf','--output',"$v/final-schematics.pdf",'hardware/popcalc.kicad_sch')
Invoke-Checked 'python' @('hardware/tools/audit_phase20.py')
Invoke-Checked 'python' @('hardware/tools/finalize_phase20.py')
