param([Parameter(Mandatory)][string]$Root,[Parameter(Mandatory)][string]$Script,[switch]$OpenModel)
$ErrorActionPreference='Stop'
$env:P1_ROOT=(Resolve-Path $Root).Path
$scriptFile=(Resolve-Path (Join-Path $PSScriptRoot $Script)).Path
$exe='C:\Program Files\Rhino 8\System\Rhino.exe'
$psi=[Diagnostics.ProcessStartInfo]::new($exe)
$psi.UseShellExecute=$false
$psi.WindowStyle='Normal'
$source=if($OpenModel){'"'+(Join-Path $env:P1_ROOT 'model.3dm')+'"'}else{'/notemplate'}
$psi.Arguments='/nosplash /scheme=DWGRhinoPilot '+$source+' /runscript="_-RunPythonScript ('+$scriptFile+') _-Exit"'
$p=[Diagnostics.Process]::Start($psi)
[pscustomobject]@{pid=$p.Id;exe=$exe;start=$p.StartTime.ToString('o');args=$psi.Arguments} | ConvertTo-Json | Set-Content (Join-Path $env:P1_ROOT ('logs\'+$Script+'.launch.json'))
$p.Id
