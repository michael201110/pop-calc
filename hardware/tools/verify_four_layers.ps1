$ErrorActionPreference='Stop'
$bin=Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0\bin'
$cli=Join-Path $bin 'kicad-cli.exe'
$v='hardware/validation/four-layer-conversion'
function Check([string]$exe,[string[]]$arguments){
    & $exe @arguments
    if($LASTEXITCODE -ne 0){throw "$exe failed: $LASTEXITCODE"}
}
Check $cli @('pcb','drc','--format','json','--schematic-parity','--output',"$v/drc-after.json",'hardware/popcalc.kicad_pcb')
Check $cli @('sch','erc','--format','json','--output',"$v/erc-after.json",'hardware/popcalc.kicad_sch')
Check $cli @('sch','export','netlist','--format','kicadsexpr','--output',"$v/current.net",'hardware/popcalc.kicad_sch')
Check 'python' @('hardware/tools/check_netlist.py',"$v/current.net","$v/netlist-audit.json")
Check (Join-Path $bin 'python.exe') @('hardware/tools/verify_four_layers.py')
