$ErrorActionPreference = 'Stop'
$native = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli = Join-Path $native 'kicad-cli.exe'
$v = 'hardware/validation/phase22'
$p = 'hardware/rev1/proposals/phase22'
function Invoke-Checked([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed: $LASTEXITCODE" }
}
# Review only: do not invoke old phase migrations or apply proposed parts/rules.
Invoke-Checked 'python' @('hardware/tools/phase22_sd_review.py')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/erc-final.json",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/erc-expanded-final.json","$v/expanded-final/popcalc.kicad_sch")
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/final.net",'hardware/popcalc.kicad_sch')
Invoke-Checked $cli @('sch','erc','--format','json','--output',"$v/sd-review-erc.json","$p/sd-power-review.kicad_sch")
Invoke-Checked $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/sd-review.net","$p/sd-power-review.kicad_sch")
Invoke-Checked $cli @('sch','export','pdf','--output',"$p/sd-power-review.pdf","$p/sd-power-review.kicad_sch")
Invoke-Checked $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$v/drc.json",'hardware/popcalc.kicad_pcb')
foreach ($fixture in @('rnm-baseline','rnm-local-review','rnm-negative-control')) {
    Invoke-Checked $cli @('pcb','drc','--format','json','--output',"$v/$fixture-drc.json","$v/$fixture.kicad_pcb")
}
Invoke-Checked (Join-Path $native 'python.exe') @('hardware/tools/phase22_native.py')
Invoke-Checked (Join-Path $native 'python.exe') @('hardware/tools/audit_footprints.py','hardware/rev1/connectivity.json',"$v/footprint-pad-audit.csv")
Invoke-Checked 'python' @('hardware/tools/check_netlist.py',"$v/final.net","$v/netlist-audit.json")
Invoke-Checked 'python' @('.tools/idf/components/partition_table/gen_esp32part.py','--flash-size','16MB',"$p/16mb-review.csv","$v/partitions.bin")
Invoke-Checked 'python' @('.tools/idf/components/partition_table/gen_esp32part.py',"$v/partitions.bin","$v/partition-roundtrip.csv")
Invoke-Checked 'python' @('hardware/tools/phase22_calculations.py')
Invoke-Checked 'python' @('hardware/tools/audit_phase22.py')
