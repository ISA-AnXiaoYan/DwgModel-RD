param([Parameter(Mandatory)][string]$Run,[ValidateSet('t3','original')][string]$Variant)
$ErrorActionPreference='Stop'
$env:PILOT_RUN=(Resolve-Path -LiteralPath $Run).Path
$env:PILOT_VARIANT=$Variant
$work=Join-Path $env:PILOT_RUN 'work'
$logs=Join-Path $env:PILOT_RUN 'logs'
$dll=Join-Path $PSScriptRoot 'bin\Release\net8.0-windows\Pilot.dll'
if(!(Test-Path -LiteralPath $dll)){throw 'Build Pilot.csproj first'}
$session=Join-Path $work ($Variant+'-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $session | Out-Null
$hostFile=Join-Path $session 'host.dwg'
Copy-Item -LiteralPath (Join-Path $Run '00_input\t3.dwg') -Destination $hostFile
(Get-Item -LiteralPath $hostFile).IsReadOnly=$false
$plugin=$dll.Replace('\','/')
$trust=[IO.Path]::GetDirectoryName($dll).Replace('\','/')
$scriptPath=Join-Path $session 'read.scr'
@('(setq pilotTrust (getvar "TRUSTEDPATHS"))',('(setvar "TRUSTEDPATHS" (strcat pilotTrust ";'+$trust+'"))'),('(command "_.NETLOAD" "'+$plugin+'")'),'(setvar "TRUSTEDPATHS" pilotTrust)','PILOTREAD','_.QUIT','_N') | Set-Content $scriptPath -Encoding ascii
$exe='D:\cad2025\AutoCAD 2025\accoreconsole.exe'
$psi=[Diagnostics.ProcessStartInfo]::new($exe)
$psi.UseShellExecute=$false
$psi.CreateNoWindow=$true
$psi.RedirectStandardOutput=$psi.RedirectStandardError=$true
$psi.StandardOutputEncoding=$psi.StandardErrorEncoding=[Text.Encoding]::Unicode
foreach($arg in '/i',$hostFile,'/s',$scriptPath,'/isolate','Pilot20261201',(Join-Path $session 'profile'),'/suppressgraphics'){$psi.ArgumentList.Add($arg)}
$p=[Diagnostics.Process]::Start($psi)
$stdout=$p.StandardOutput.ReadToEndAsync()
$stderr=$p.StandardError.ReadToEndAsync()
if(!$p.WaitForExit(90000)){$p.Kill($true);$p.WaitForExit();throw 'Dedicated console timeout'}
$stdout.Result | Set-Content "$logs\$Variant-native-out.txt" -Encoding utf8
$stderr.Result | Set-Content "$logs\$Variant-native-errors.txt" -Encoding utf8
[pscustomobject]@{pid=$p.Id;exit=$p.ExitCode;exe=$exe;dll_sha256=(Get-FileHash $dll).Hash;variant=$Variant} | ConvertTo-Json | Set-Content "$logs\$Variant-console.json"
if($p.ExitCode -ne 0){throw "Native read failed: $Variant, $($p.ExitCode)"}

