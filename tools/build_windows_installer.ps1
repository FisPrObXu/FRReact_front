param(
    [string]$SourceRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$BuildRoot = "",
    [string]$OutputDir = "",
    [string]$PythonExe = "",
    [string]$ISCC = "",
    [string]$Version = "",
    [string]$BuildId = "",
    [switch]$SkipInstaller,
    [switch]$SkipSmoke
)
$ErrorActionPreference = "Stop"

function Fail([string]$Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    exit 1
}
function Find-First([string[]]$Candidates) {
    foreach ($candidate in $Candidates) {
        if ($candidate -and (Test-Path -LiteralPath $candidate)) { return $candidate }
    }
    return ""
}

$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
if (-not $BuildRoot) { $BuildRoot = Join-Path $SourceRoot "build\windows" }
if (-not $OutputDir) { $OutputDir = Join-Path $SourceRoot "dist\windows" }
$BuildRoot = [IO.Path]::GetFullPath($BuildRoot)
$OutputDir = [IO.Path]::GetFullPath($OutputDir)
if (-not (Test-Path -LiteralPath (Join-Path $SourceRoot "frreact_workbench\__main__.py"))) {
    Fail "SourceRoot does not look like FRReact_front: $SourceRoot"
}
if (-not $PythonExe) {
    $PythonExe = Find-First @(
        (Join-Path $env:LOCALAPPDATA "FRReactBuild\venv310\Scripts\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python310\python.exe")
    )
}
if (-not $PythonExe -or -not (Test-Path -LiteralPath $PythonExe)) {
    Fail "Independent build Python not found. Pass -PythonExe explicitly."
}
if ($PythonExe -match 'Dragonfly') {
    Fail "Build Python must not come from Dragonfly: $PythonExe"
}
if (-not $ISCC) {
    $ISCC = Find-First @(
        (Join-Path $env:LOCALAPPDATA "Programs\Inno\ISCC.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    )
}
if (-not $SkipInstaller -and (-not $ISCC -or -not (Test-Path -LiteralPath $ISCC))) {
    Fail "Inno Setup ISCC.exe not found. Pass -ISCC explicitly or install Inno Setup 6."
}

. (Join-Path $PSScriptRoot "product_version.ps1")
$productVersion = Get-FRReactProductVersion $SourceRoot
if ($Version -and $Version -notin @($productVersion, "v$productVersion")) {
    Fail "Version does not match the product source."
}

$pythonVersion = (& $PythonExe --version | Out-String).Trim()
if ($pythonVersion -notmatch '^Python 3\.10\.') {
    Fail "Independent build Python must be 3.10.x; got $pythonVersion"
}
$pyinstallerVersion = (& $PythonExe -c "import PyInstaller; print(PyInstaller.__version__)" | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or -not $pyinstallerVersion) { Fail "PyInstaller is not available in $PythonExe" }
$innoVersion = "not-run"
if ($ISCC -and (Test-Path -LiteralPath $ISCC)) {
    try {
        $entry = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
            Where-Object { $_.DisplayName -like "Inno Setup*" -and $_.DisplayVersion } |
            Sort-Object DisplayVersion -Descending | Select-Object -First 1
        if ($entry) { $innoVersion = [string]$entry.DisplayVersion }
    } catch { }
    if ($innoVersion -eq "not-run") {
        $innoVersion = (Get-Item -LiteralPath $ISCC).VersionInfo.ProductVersion
        if (-not $innoVersion -or $innoVersion -eq "0.0.0.0") { $innoVersion = "6.x" }
    }
}

$metaDir = Join-Path $BuildRoot "meta"
$pyiWork = Join-Path $BuildRoot "pyinstaller\work"
$pyiDist = Join-Path $BuildRoot "pyinstaller\dist"
$bundle = Join-Path $BuildRoot "bundle"
$smokeDir = Join-Path $BuildRoot "smoke"
if (Test-Path -LiteralPath $BuildRoot) { Remove-Item -LiteralPath $BuildRoot -Recurse -Force }
if (Test-Path -LiteralPath $OutputDir) { Remove-Item -LiteralPath $OutputDir -Recurse -Force }
New-Item -ItemType Directory -Path $metaDir, $pyiWork, $pyiDist, $smokeDir, $OutputDir -Force | Out-Null

Write-Host "FRReact_front $productVersion Windows installer build"
Write-Host "  source:       $SourceRoot"
Write-Host "  build root:   $BuildRoot"
Write-Host "  output:       $OutputDir"
Write-Host "  python:       $PythonExe ($pythonVersion)"
Write-Host "  pyinstaller:  $pyinstallerVersion"
Write-Host "  inno setup:   $innoVersion"

$buildInfo = Join-Path $metaDir "build_info.json"
$buildManifest = Join-Path $metaDir "BUILD_MANIFEST.json"
$makeManifest = Join-Path $SourceRoot "packaging\windows\make_build_manifest.py"
$manifestArgs = @(
    $makeManifest, "--repo", $SourceRoot, "--build-info", $buildInfo,
    "--manifest", $buildManifest, "--python-version", $pythonVersion,
    "--pyinstaller-version", $pyinstallerVersion, "--inno-version", $innoVersion
)
if ($BuildId) { $manifestArgs += @("--build-id", $BuildId) }
$buildId = (& $PythonExe @manifestArgs | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or -not $buildId) { Fail "Failed to create build manifest." }
Write-Host "  build id:     $buildId"

Write-Host "1/6 PyInstaller onedir build"
$oldSourceRoot = $env:FRREACT_SOURCE_ROOT
$oldBuildInfo = $env:FRREACT_BUILD_INFO_FILE
$oldIcon = $env:FRREACT_APP_ICON
try {
    $env:FRREACT_SOURCE_ROOT = $SourceRoot
    $env:FRREACT_BUILD_INFO_FILE = $buildInfo
    $env:FRREACT_APP_ICON = Join-Path $SourceRoot "packaging\windows\frreact_front.ico"
    Push-Location $SourceRoot
    & $PythonExe -m PyInstaller --noconfirm --clean --log-level WARN `
        --workpath $pyiWork --distpath $pyiDist `
        (Join-Path $SourceRoot "packaging\windows\FRReact_front.spec")
    if ($LASTEXITCODE -ne 0) { Fail "PyInstaller failed." }
} finally {
    Pop-Location
    $env:FRREACT_SOURCE_ROOT = $oldSourceRoot
    $env:FRREACT_BUILD_INFO_FILE = $oldBuildInfo
    $env:FRREACT_APP_ICON = $oldIcon
}
$pyiApp = Join-Path $pyiDist "FRReact_front"
if (-not (Test-Path -LiteralPath (Join-Path $pyiApp "FRReact_front.exe"))) {
    Fail "PyInstaller output missing FRReact_front.exe: $pyiApp"
}
$moved = $false
for ($attempt = 0; $attempt -lt 8 -and -not $moved; $attempt++) {
    try {
        Move-Item -LiteralPath $pyiApp -Destination $bundle -ErrorAction Stop
        $moved = $true
    } catch {
        Start-Sleep -Milliseconds 750
    }
}
if (-not $moved) { Fail "Could not move PyInstaller output (locked or access denied): $pyiApp" }

Write-Host "2/6 Collect licenses, build manifest and install manifest"
& $PythonExe (Join-Path $SourceRoot "packaging\windows\collect_licenses.py") $bundle
if ($LASTEXITCODE -ne 0) { Fail "License collection failed." }
Copy-Item -LiteralPath $buildManifest -Destination (Join-Path $bundle "BUILD_MANIFEST.json") -Force
$bundleDocs = Join-Path $bundle "docs"
if (-not (Test-Path -LiteralPath $bundleDocs)) { New-Item -ItemType Directory -Path $bundleDocs -Force | Out-Null }
$installDoc = Join-Path $SourceRoot "packaging\windows\FRReact_front_1.0_Install_Update_Uninstall.md"
if (Test-Path -LiteralPath $installDoc) {
    Copy-Item -LiteralPath $installDoc -Destination (Join-Path $bundleDocs (Split-Path -Leaf $installDoc)) -Force
}
$bundlePackage = Join-Path $bundle "frreact_workbench"
if (-not (Test-Path -LiteralPath $bundlePackage)) { New-Item -ItemType Directory -Path $bundlePackage -Force | Out-Null }
Copy-Item -LiteralPath $buildInfo -Destination (Join-Path $bundlePackage "build_info.json") -Force
# Refresh the source build identity so source-mode diagnostics agree with the build.
Copy-Item -LiteralPath $buildInfo -Destination (Join-Path $SourceRoot "frreact_workbench\build_info.json") -Force
& $PythonExe (Join-Path $SourceRoot "packaging\windows\write_install_manifest.py") $bundle
if ($LASTEXITCODE -ne 0) { Fail "Install manifest creation failed." }

if (-not $SkipSmoke) {
    Write-Host "3/6 Frozen smoke check"
    $smokeAppData = Join-Path $smokeDir "appdata"
    $smokeReport = Join-Path $smokeDir "frozen_diagnostics.json"
    $oldAppData = $env:FRREACT_FRONT_APP_DATA
    $oldQt = $env:QT_QPA_PLATFORM
    try {
        $env:FRREACT_FRONT_APP_DATA = $smokeAppData
        $env:QT_QPA_PLATFORM = "offscreen"
        $proc = Start-Process -FilePath (Join-Path $bundle "FRReact_front.exe") `
            -ArgumentList @("--diagnostics", $smokeReport) -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -ne 0) { Fail "Frozen diagnostics exited with $($proc.ExitCode)." }
    } finally {
        $env:FRREACT_FRONT_APP_DATA = $oldAppData
        $env:QT_QPA_PLATFORM = $oldQt
    }
    if (-not (Test-Path -LiteralPath $smokeReport)) { Fail "Frozen diagnostics report missing: $smokeReport" }
    $diag = Get-Content -LiteralPath $smokeReport -Raw | ConvertFrom-Json
    if (-not $diag.frozen) { Fail "Diagnostics did not report frozen=True." }
    if (-not $diag.manual_exists) { Fail "Bundled user guide is missing." }
    if (-not $diag.examples -or $diag.examples.Count -lt 1) { Fail "Bundled examples are missing." }
    $badModules = @($diag.modules.PSObject.Properties | Where-Object { $_.Value -match '^ERROR' })
    Write-Host "  modules: $($diag.modules.PSObject.Properties.Name -join ', ')"
    if ($badModules.Count -gt 0) {
        Write-Host "  module warnings:"
        $badModules | ForEach-Object { Write-Host "    $($_.Name): $($_.Value)" }
    }
    Copy-Item -LiteralPath $smokeReport -Destination (Join-Path $OutputDir "frozen_diagnostics.json") -Force

    $selfTestDir = Join-Path $smokeDir "self_test"
    $selfTestReport = Join-Path $selfTestDir "self_test_report.json"
    $oldAppData = $env:FRREACT_FRONT_APP_DATA
    $oldQt = $env:QT_QPA_PLATFORM
    try {
        $env:FRREACT_FRONT_APP_DATA = Join-Path $selfTestDir "appdata"
        $env:QT_QPA_PLATFORM = "offscreen"
        $selfProc = Start-Process -FilePath (Join-Path $bundle "FRReact_front.exe") `
            -ArgumentList @("--self-test", $selfTestDir) -Wait -PassThru -NoNewWindow
        if ($selfProc.ExitCode -ne 0) { Fail "Frozen self-test exited with $($selfProc.ExitCode)." }
    } finally {
        $env:FRREACT_FRONT_APP_DATA = $oldAppData
        $env:QT_QPA_PLATFORM = $oldQt
    }
    if (-not (Test-Path -LiteralPath $selfTestReport)) { Fail "Frozen self-test report missing: $selfTestReport" }
    $selfDoc = Get-Content -LiteralPath $selfTestReport -Raw | ConvertFrom-Json
    if (-not $selfDoc.ok) { Fail "Frozen self-test failed: $($selfDoc.errors -join '; ')" }
    Copy-Item -LiteralPath $selfTestReport -Destination (Join-Path $OutputDir "frozen_self_test.json") -Force
    Write-Host "  frozen self-test: PASS ($($selfDoc.steps.Count) steps)"
} else {
    Write-Host "3/6 Frozen smoke check skipped"
}

if (-not $SkipInstaller) {
    Write-Host "4/6 Compile Inno Setup installer"
    $iss = Join-Path $SourceRoot "packaging\windows\FRReact_front.iss"
    & $ISCC "/DAppVersion=$productVersion" "/DBundleDir=$bundle" `
        "/DOutputDir=$OutputDir" "/DBuildId=$buildId" $iss
    if ($LASTEXITCODE -ne 0) { Fail "Inno Setup compilation failed." }
    $setup = Join-Path $OutputDir "FRReact_front-$productVersion-Windows-x64-Setup.exe"
    if (-not (Test-Path -LiteralPath $setup)) { Fail "Installer output not found: $setup" }
    Copy-Item -LiteralPath $buildManifest -Destination (Join-Path $OutputDir "BUILD_MANIFEST.json") -Force
    $hash = (Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash.ToLowerInvariant()
    $manifestHash = (Get-FileHash -LiteralPath (Join-Path $OutputDir "BUILD_MANIFEST.json") -Algorithm SHA256).Hash.ToLowerInvariant()
    @(
        "$hash  $(Split-Path -Leaf $setup)",
        "$manifestHash  BUILD_MANIFEST.json"
    ) | Set-Content -LiteralPath (Join-Path $OutputDir "SHA256SUMS.txt") -Encoding ASCII
    Write-Host "  setup: $setup"
    Write-Host "  sha256: $hash"
} else {
    Write-Host "4/6 Installer compilation skipped"
}

Write-Host "5/6 Copy documentation"
$docsOut = Join-Path $OutputDir "docs"
New-Item -ItemType Directory -Path $docsOut -Force | Out-Null
foreach ($name in @("FRReact_front_1.0_Install_Update_Uninstall.md", "THIRD_PARTY_LICENSES.txt")) {
    $candidate = Join-Path $SourceRoot "packaging\windows\$name"
    if (Test-Path -LiteralPath $candidate) { Copy-Item -LiteralPath $candidate -Destination $docsOut -Force }
}

Write-Host "6/6 Done"
Get-ChildItem -LiteralPath $OutputDir -File | Select-Object Name, Length | Format-Table -AutoSize | Out-String
