param([Parameter(Mandatory)][string]$Runtime,[Parameter(Mandatory)][string]$Destino)
$ErrorActionPreference='Stop'
$Runtime=(Resolve-Path -LiteralPath $Runtime).Path
if(Test-Path -LiteralPath $Destino){throw 'Destino existente'}
$dest=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destino)
if($dest.StartsWith($Runtime+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Escolha outro destino'}
New-Item -ItemType Directory -Path $dest | Out-Null
foreach($item in 'Preparar.cmd','preparar_qt.py','qt.sha256','components.lock.json','assets','docs','kc_scale','translations','LICENSE','PRIVACY.md','SECURITY.md','THIRD_PARTY_NOTICES.md','requirements.txt','Iniciar.cmd','Instalar-Fundo.cmd','instalar_fundo.py'){
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination $dest -Recurse -Exclude '*.pyc','__pycache__'
}
Copy-Item -LiteralPath "$PSScriptRoot/manual-portatil.md" -Destination "$dest/README.md"
foreach($line in Get-Content "$PSScriptRoot/runtime.sha256" -Encoding utf8){
    $sum,$file=$line -split '  ',2
    if($file -match '(^/|\\|:|\.\.)'){throw 'Caminho invalido'}
    $src=Join-Path $Runtime $file
    $target=Join-Path "$dest/runtime" $file
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    Copy-Item -LiteralPath $src -Destination $target
    if((Get-FileHash -LiteralPath $target).Hash -ne $sum){throw "SHA-256 $file"}
}
Set-Content -LiteralPath "$dest/runtime/Lib/site-packages/kc-qt.pth" -Encoding ascii -Value 'kc-qt'
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /target:winexe /r:Microsoft.CSharp.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /platform:x64 /codepage:65001 "/win32manifest:$PSScriptRoot\app.manifest" "/win32icon:$dest\assets\V2.ico" "/out:$dest\Preparar dependencias.exe" "$PSScriptRoot\DependencySetup.cs"
if($LASTEXITCODE -ne 0){throw 'Erro do compilador'}





