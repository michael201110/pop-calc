$ErrorActionPreference = 'Stop'
$native = Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli = Join-Path $native 'kicad-cli.exe'
$v = 'hardware/validation/storage-revision'
$p = 'hardware/rev1/proposals/spi-nor'
function Check([string]$program, [string[]]$arguments) {
    & $program @arguments
    if ($LASTEXITCODE -ne 0) { throw "$program failed: $LASTEXITCODE" }
}
# Current read-only acceptance, not a replay of a schematic migration.
Check 'python' @('hardware/tools/prepare_storage_diagnostics.py')
Check $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/after.net",'hardware/popcalc.kicad_sch')
Check $cli @('sch','erc','--format','json','--output',"$v/erc-after.json",'hardware/popcalc.kicad_sch')
Check $cli @('sch','erc','--format','json','--output',"$v/erc-expanded-after.json","$v/expanded-after/popcalc.kicad_sch")
Check $cli @('sch','erc','--format','json','--output',"$v/erc-expanded-before.json","$v/expanded-before/popcalc.kicad_sch")
Check $cli @('sch','erc','--format','json','--output',"$v/spi-review-erc.json","$p/spi-nor-review.kicad_sch")
Check $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/spi-review.net","$p/spi-nor-review.kicad_sch")
Check $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$v/drc-unchanged-pcb.json",'hardware/popcalc.kicad_pcb')
Check (Join-Path $native 'python.exe') @('hardware/tools/audit_footprints.py','hardware/rev1/connectivity.json',"$v/footprint-pad-audit.csv")
Check (Join-Path $native 'python.exe') @('hardware/tools/spi_nor_native_audit.py')
Check 'python' @('hardware/tools/check_netlist.py',"$v/after.net","$v/netlist-audit.json")
Check 'python' @('hardware/tools/audit_storage_revision.py')
