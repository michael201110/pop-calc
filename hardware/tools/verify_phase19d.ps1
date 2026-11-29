$ErrorActionPreference = 'Stop'
$native = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli = Join-Path $native 'kicad-cli.exe'
$v = 'hardware/validation/phase19d'
function Invoke-Checked([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed: $LASTEXITCODE" }
}
Invoke-Checked 'python' @('hardware/tools/phase19d_proposals.py')
Invoke-Checked 'python' @('hardware/tools/phase19d_sd_review.py')
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/sd-review.net",'hardware/rev1/proposals/phase19d/sd-power-review.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/sd-review-erc.json",'hardware/rev1/proposals/phase19d/sd-power-review.kicad_sch')
Invoke-Checked $cli @('sch','export','pdf','--output','hardware/rev1/proposals/phase19d/sd-power-review.pdf','hardware/rev1/proposals/phase19d/sd-power-review.kicad_sch')
Invoke-Checked $cli @('sch','export','svg','--output',"$v/sd-review-svg",'hardware/rev1/proposals/phase19d/sd-power-review.kicad_sch')
Invoke-Checked 'python' @('hardware/tools/phase19d_decisions.py')
Invoke-Checked 'python' @('hardware/tools/prepare_phase19d_validation.py')
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/final.net",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/erc-final.json",'hardware/popcalc.kicad_sch')
foreach ($mode in @('before','final')) {
    Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/erc-expanded-$mode.json","$v/expanded-$mode/popcalc.kicad_sch")
}
Invoke-Checked $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$v/pcb-drc.json",'hardware/popcalc.kicad_pcb')
Invoke-Checked (Join-Path $native 'python.exe') @('hardware/tools/audit_footprints.py','hardware/rev1/connectivity.json',"$v/footprint-pad-audit.csv")
Invoke-Checked 'python' @('hardware/tools/check_netlist.py',"$v/final.net","$v/netlist-audit.json")
Invoke-Checked (Join-Path $native 'python.exe') @('hardware/tools/phase19d_native.py')
foreach ($fixture in @('rnm-baseline','rnm-local-review','rnm-negative-control')) {
    Invoke-Checked $cli @('pcb','drc','--format','json','--output',"$v/$fixture-drc.json","$v/$fixture.kicad_pcb")
}
Invoke-Checked 'python' @('hardware/tools/audit_phase19d.py')
Invoke-Checked 'python' @('hardware/tools/finalize_phase19d.py')
