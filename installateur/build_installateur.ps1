# Construit l'installateur Windows d'incidents-app : Python embarque + roue + dependances.
#
# Depuis la racine du depot, environnement du projet active, roue construite :
#   python scripts/preparer_roue.py ; python -m build
#   powershell -ExecutionPolicy Bypass -File installateur\build_installateur.ps1
# Options : -SansCompilation (prepare et verifie build\app sans Inno Setup),
#           -Roue dist\...whl, -PythonVersion 3.13.9
param(
    [string]$Roue,
    [string]$PythonVersion,
    [switch]$SansCompilation
)
$ErrorActionPreference = "Stop"
$Ici = $PSScriptRoot
$Racine = Split-Path -Parent $Ici
$Build = Join-Path $Ici "build"
$App = Join-Path $Build "app"
$Cache = Join-Path $Build "cache"
$Paquets = Join-Path $App "python\Lib\site-packages"

function Ok([string]$m) { Write-Host "OK      $m" }
function Echec([string]$m) { Write-Host "ECHEC   $m" -ForegroundColor Red; exit 1 }
function Lancer([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { Echec "$exe $($arguments -join ' ') (code $LASTEXITCODE)" }
}

# ---------------------------------------------------------------- 1. Verifications
$Python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $Python) { Echec "python introuvable : activez l'environnement qui a entraine le modele" }
if (-not $Roue) {
    $Roue = (Get-ChildItem (Join-Path $Racine "dist\*.whl") | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
if (-not $Roue -or -not (Test-Path $Roue)) { Echec "aucune roue dans dist\ : python -m build" }
$Roue = (Resolve-Path $Roue).Path
$Version = (Split-Path $Roue -Leaf).Split("-")[1]
Ok "roue : $(Split-Path $Roue -Leaf) (version $Version)"
if (-not $PythonVersion) { $PythonVersion = (& $Python -c "import platform; print(platform.python_version())").Trim() }
$Court = ($PythonVersion.Split(".")[0..1] -join "")
Ok "python : $PythonVersion (environnement $Python)"
$Iscc = $null
if (-not $SansCompilation) {
    $candidats = @((Get-Command iscc -ErrorAction SilentlyContinue).Source,
                   "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
                   "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
                   "$env:ProgramFiles\Inno Setup 6\ISCC.exe")
    $Iscc = $candidats | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    if (-not $Iscc) { Echec "Inno Setup introuvable : winget install JRSoftware.InnoSetup (ou -SansCompilation)" }
    Ok "Inno Setup : $Iscc"
}

# ---------------------------------------------------------------- 2. Python embarque
if (Test-Path $App) { Remove-Item -Recurse -Force $App }
New-Item -ItemType Directory -Force $Cache, (Join-Path $App "python") | Out-Null
$Zip = Join-Path $Cache "python-$PythonVersion-embed-amd64.zip"
if (-not (Test-Path $Zip)) {
    $Url = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
    try { Invoke-WebRequest -Uri $Url -OutFile $Zip -UseBasicParsing }
    catch { Echec "telechargement impossible : $Url (version sans paquet embarque ? -PythonVersion)" }
}
Expand-Archive -Path $Zip -DestinationPath (Join-Path $App "python") -Force
# Le fichier ._pth fixe la liste exacte des dossiers d'import : PYTHONPATH et tout autre Python sont ignores
$Pth = Join-Path $App "python\python$Court._pth"
[IO.File]::WriteAllLines($Pth, [string[]]@("python$Court.zip", ".", "Lib\site-packages"))
Ok "python$Court._pth : python$Court.zip ; . ; Lib\site-packages"

# ---------------------------------------------------------------- 3. Installation
# Memes versions que l'environnement qui a entraine le modele : le .joblib se relit a l'identique
$Contraintes = Join-Path $Build "contraintes.txt"
$gel = & $Python -m pip freeze --exclude-editable | Where-Object { $_ -notmatch "^incidents[-_]app" -and $_ -match "==" }
[IO.File]::WriteAllLines($Contraintes, [string[]]$gel)
Lancer $Python @("-m", "pip", "install", "--quiet", "--disable-pip-version-check",
    "--target", $Paquets, "--platform", "win_amd64", "--python-version", $Court,
    "--implementation", "cp", "--only-binary=:all:",
    "--extra-index-url", "https://download.pytorch.org/whl/cpu",
    "-c", $Contraintes, $Roue)
Get-ChildItem $Paquets -Directory -Filter "*.dist-info" | Sort-Object Name |
    ForEach-Object { Write-Host "  + $($_.Name -replace '\.dist-info$', '')" }
# Le modele d'embedding des runbooks voyage avec l'application : rien n'est telecharge chez le client
$Hf = Join-Path $env:USERPROFILE ".cache\huggingface\hub\models--sentence-transformers--all-MiniLM-L6-v2"
if (-not (Test-Path $Hf)) { Echec "modele d'embedding absent du cache : lancez une fois incidents index" }
New-Item -ItemType Directory -Force (Join-Path $App "hf\hub") | Out-Null
Copy-Item -Recurse $Hf (Join-Path $App "hf\hub\")
Copy-Item (Join-Path $Ici "incidents.cmd") $App
Ok "build\app prepare"

# ---------------------------------------------------------------- 4. Verification, comme le client
$Commande = Join-Path $App "incidents.cmd"
$Essai = Join-Path $Build "essai"
if (Test-Path $Essai) { Remove-Item -Recurse -Force $Essai }
New-Item -ItemType Directory $Essai | Out-Null
$env:INCIDENTS_INDEX = Join-Path $Essai "index"
Push-Location $Essai  # hors du depot : ni data\runbooks ni models\ a portee
# PowerShell 5.1 transforme en erreur toute sortie d'erreur redirigee d'un programme : on lit les codes
$ErrorActionPreference = "Continue"
try {
    $v = (& $Commande --version | Out-String).Trim()
    if ($v -ne "incidents-app $Version") { Echec "version : '$v'" }
    Ok "incidents --version : $v"
    $p = (& $Commande predict "My account is locked after several failed login attempts" | Out-String).Trim()
    if ($p -notmatch '"label": "Access"') { Echec "prediction : $p" }
    Ok "incidents predict : $p"
    & $Commande predict " " 2>$null | Out-Null
    if ($LASTEXITCODE -ne 2) { Echec "texte vide : code $LASTEXITCODE au lieu de 2" }
    Ok "texte vide refuse, code 2"
    $r = (& $Commande resolve "My account is locked after several failed login attempts" 2>$null | Out-String)
    if ($r -notmatch "Source : Access\.md > Compte verrouill") { Echec "mission complete : $r" }
    Ok "incidents resolve : procedure citee, hors ligne"
    # L'interface web est servie par l'API installee : on la demarre comme le client (port libre 8765)
    $env:API_KEYS = "cle-de-verification-installateur:client"
    $Serveur = Start-Process -FilePath $Commande -ArgumentList "serve", "--port", "8765" -PassThru -WindowStyle Hidden
    try {
        $Page = $null
        foreach ($i in 1..60) {
            try { $Page = Invoke-WebRequest "http://127.0.0.1:8765/" -UseBasicParsing -TimeoutSec 2; break } catch { Start-Sleep 2 }
        }
        if (-not $Page -or $Page.Content -notmatch "incidentsIT") { Echec "interface web non servie sur /" }
        Ok "interface web servie par l'API installee (http://127.0.0.1:8765/)"
    } finally {
        Get-CimInstance Win32_Process -Filter "ParentProcessId=$($Serveur.Id)" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
        Stop-Process -Id $Serveur.Id -Force -ErrorAction SilentlyContinue
        Remove-Item Env:\API_KEYS
    }
    $versions = "import sklearn, numpy, joblib; print(sklearn.__version__, numpy.__version__, joblib.__version__)"
    $embarque = (& (Join-Path $App "python\python.exe") -c $versions | Out-String).Trim()
    $entraine = (& $Python -c $versions | Out-String).Trim()
    if ($embarque -ne $entraine) { Echec "versions incoherentes avec le modele : $embarque contre $entraine" }
    Ok "versions identiques a l'entrainement (scikit-learn, numpy, joblib) : $embarque"
} finally {
    Pop-Location
    Remove-Item Env:\INCIDENTS_INDEX
    $ErrorActionPreference = "Stop"
}
$Taille = (Get-ChildItem $App -Recurse -File | Measure-Object Length -Sum).Sum / 1MB
Ok ("build\app : {0:N0} Mo" -f $Taille)

# ---------------------------------------------------------------- 5. Compilation
if ($SansCompilation) { Write-Host "Compilation sautee (-SansCompilation)"; exit 0 }
Push-Location $Ici
try { Lancer $Iscc @("/Q", "/DVersion=$Version", "incidents-app.iss") } finally { Pop-Location }
$Setup = Join-Path $Ici "Output\incidents-app-$Version-setup.exe"
Ok ("Installateur : $Setup ({0:N0} Mo)" -f ((Get-Item $Setup).Length / 1MB))
Write-Host "Empreinte a publier avec la release : $((Get-FileHash $Setup -Algorithm SHA256).Hash)"
