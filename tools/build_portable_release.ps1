param(
    [string]$SourceRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$OutputDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "generated"),
    [string]$PythonBase = (Join-Path $env:LOCALAPPDATA "Programs\Python\Python310"),
    [string]$Version = "",
    [ValidatePattern("^[0-9a-f]{40}$")][string]$SourceCommit,
    [string]$Stamp = (Get-Date -Format "yyyyMMdd"),
    [switch]$SkipRuntime,
    [switch]$SkipSmoke
)
$ErrorActionPreference = "Stop"

function Fail([string]$Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
    exit 1
}
function Copy-Tree([string]$From, [string]$To, [string[]]$ExcludeDirs = @()) {
    if (-not (Test-Path -LiteralPath $From)) { throw "Source directory not found: $From" }
    $roboArgs = @($From, $To, "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP", "/R:1", "/W:1")
    foreach ($dir in $ExcludeDirs) { $roboArgs += @("/XD", $dir) }
    & robocopy @roboArgs | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy failed ($LASTEXITCODE): $From -> $To" }
}
function Copy-IfExists([string]$From, [string]$To) {
    if (Test-Path -LiteralPath $From) { Copy-Item -LiteralPath $From -Destination $To -Force }
}

$SourceRoot = [IO.Path]::GetFullPath($SourceRoot)
$OutputDir = [IO.Path]::GetFullPath($OutputDir)
. (Join-Path $PSScriptRoot "product_version.ps1")
$productVersion = Get-FRReactProductVersion $SourceRoot
if ($Version -and $Version -notin @($productVersion, "v$productVersion")) {
    Fail "Version does not match the product source."
}
$tag = "v$productVersion"
$asset = "FRReact_front-$tag.zip"
$zipPath = Join-Path $OutputDir $asset
if (Test-Path -LiteralPath $zipPath) { Fail "Output already exists: $zipPath" }
if (-not (Test-Path -LiteralPath (Join-Path $SourceRoot "frreact_workbench\__main__.py"))) {
    Fail "SourceRoot does not look like the FRReact project: $SourceRoot"
}
if (-not $SkipRuntime -and -not (Test-Path -LiteralPath (Join-Path $PythonBase "python.exe"))) {
    Fail "PythonBase not found: $PythonBase"
}
New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
$stage = Join-Path $OutputDir ("_FRReact_release_build_" + $Stamp + "_" + [guid]::NewGuid().ToString("N").Substring(0, 6))
$pkg = Join-Path $stage "FRReact_front"
New-Item -ItemType Directory -Path $pkg -Force | Out-Null

Write-Host "Build stage: $stage"
Write-Host "1/6 Copy source and documentation"
foreach ($name in @("frreact_workbench", "frreact_front", "ctpro_workbench", "scripts", "tests", "docs")) {
    Copy-Tree (Join-Path $SourceRoot $name) (Join-Path $pkg $name) @("__pycache__", ".pytest_cache")
}
foreach ($name in @("README.md", "CHANGELOG.md", "requirements.txt",
                     "requirements.lock.txt", "run_workbench.cmd", "pytest.ini",
                     "Start_FRReact.cmd", "Install_FRReact_Plugin.cmd", "RELEASE_NOTES.md", "DATA_NOTES.md")) {
    Copy-Item -LiteralPath (Join-Path $SourceRoot $name) -Destination (Join-Path $pkg $name)
}
Get-ChildItem -LiteralPath $SourceRoot -File -Filter "*.cmd" -ErrorAction SilentlyContinue |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $pkg $_.Name) -Force }

Write-Host "2/6 Copy tools, release notes and plugin-ready files"
Copy-Tree (Join-Path $SourceRoot "tools") (Join-Path $pkg "tools") @("__pycache__")
$pluginReady = Join-Path $pkg "tools\FRReactBridge"
New-Item -ItemType Directory -Path $pluginReady -Force | Out-Null
foreach ($name in @("FRReactBridge.py", "mainform_frreact_bridge.py", "__init__.py")) {
    Copy-Item -LiteralPath (Join-Path $SourceRoot "frreact_workbench\dragonfly\plugin\$name") -Destination (Join-Path $pluginReady $name) -Force
}
$exports = Join-Path $pkg "exports\dragonfly_bridge"
New-Item -ItemType Directory -Path $exports -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $SourceRoot "exports\dragonfly_bridge\README.txt") -Destination $exports
foreach ($name in @("tools\install_frreact_plugin.ps1", "tools\product_version.ps1",
                    "frreact_workbench\dragonfly\frreact_dragonfly_bridge.py",
                    "run_frreact_front.cmd", "Install_FRReact_front_Plugin.cmd")) {
    if (-not (Test-Path -LiteralPath (Join-Path $pkg $name) -PathType Leaf)) {
        Fail "Missing package entry: $name"
    }
}
$builtAt = (Get-Date).ToString("o")
$build = [ordered]@{
    build_id = if ($SourceCommit) { $SourceCommit } else { $tag }
    built_at = $builtAt
    source = if ($SourceCommit) { "git" } else { "local build" }
    product_version = $productVersion
}
$build | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $pkg "frreact_workbench\build_info.json") -Encoding UTF8

Write-Host "3/6 Prepare runtime"
if (-not $SkipRuntime) {
    $rt = Join-Path $pkg "runtime"
    New-Item -ItemType Directory -Path $rt -Force | Out-Null
    $rootFiles = Get-ChildItem -LiteralPath $PythonBase -File | Where-Object {
        $_.Name -in @("python.exe", "pythonw.exe", "python310.dll", "python3.dll",
                      "ucrtbase.dll", "zlib.dll", "LICENSE", "LICENSE_PYTHON.txt") -or
        $_.Name -like "vcruntime*.dll" -or
        $_.Name -like "msvcp*.dll" -or
        $_.Name -like "concrt*.dll" -or
        $_.Name -like "vcamp*.dll" -or
        $_.Name -like "vcomp*.dll" -or
        $_.Name -like "api-ms-win-*.dll"
    }
    foreach ($f in $rootFiles) { Copy-Item -LiteralPath $f.FullName -Destination $rt -Force }
    Copy-Tree (Join-Path $PythonBase "DLLs") (Join-Path $rt "DLLs")
    Copy-Tree (Join-Path $PythonBase "Lib") (Join-Path $rt "Lib") @(
        (Join-Path $PythonBase "Lib\site-packages"), "__pycache__")
    $venvSite = Join-Path $SourceRoot ".venv\Lib\site-packages"
    if (-not (Test-Path -LiteralPath $venvSite)) { Fail "Virtual environment site-packages not found: $venvSite" }
    Copy-Tree $venvSite (Join-Path $rt "Lib\site-packages") @("__pycache__", ".pytest_cache")
    # Python extension modules on this workstation use conda-provided DLLs.
    # Copy only the small, tested support DLLs; do not copy MKL/conda bulk.
    $supportDlls = @(
        "ffi-8.dll", "libbz2.dll", "liblzma.dll", "libzstd.dll",
        "libjpeg.dll", "libtiff.dll", "libwebp.dll", "libwebpdecoder.dll",
        "libwebpdemux.dll", "libwebpmux.dll", "libxml2.dll",
        "libcrypto-3-x64.dll", "libssl-3-x64.dll"
    )
    foreach ($dll in $supportDlls) {
        Copy-IfExists (Join-Path $PythonBase "Library\bin\$dll") (Join-Path $rt $dll)
    }
    Copy-IfExists (Join-Path $PythonBase "Library\bin\ffi-8.dll") (Join-Path $rt "libffi-8.dll")
}

Write-Host "4/6 Write build manifest"
$runtimeVersion = "not-included"
if (-not $SkipRuntime) {
    $runtimeVersion = (& (Join-Path $pkg "runtime\python.exe") --version 2>&1 | Out-String).Trim()
}
$fileList = @(Get-ChildItem -LiteralPath $pkg -Recurse -File)
$totalBytes = ($fileList | Measure-Object Length -Sum).Sum
$manifest = [ordered]@{
    product = "FRReact_front"
    platform = "FRReact"
    description_en = "Fluid$([char]0x2013)Rock Reactive Transport Simulator"
    product_version = $productVersion
    package_version = $productVersion
    release_tag = $tag
    release_asset_name = $asset
    source_commit = $SourceCommit
    built_at = $builtAt
    runtime = if ($SkipRuntime) { "excluded" } else { "bundled" }
    runtime_version = $runtimeVersion
    included = @("frreact_workbench", "frreact_front", "ctpro_workbench", "scripts", "tests", "docs", "exports", "tools", "packaging") + $(if (-not $SkipRuntime) { @("runtime") })
    excluded = @("external projects", "results", "dragonfly_import",
                 ".venv", ".pytest_cache", "large multiroi_ui_project_* scratch projects")
    payload_file_count = $fileList.Count
    payload_bytes = [int64]$totalBytes
    payload_gib = [math]::Round($totalBytes / 1GB, 2)
    launch = "Start_FRReact.cmd"
    plugin_install = "Install_FRReact_Plugin.cmd"
    bridge_exchange = "FRReact_front/exports/dragonfly_bridge"
    notes = "Source, tests, documentation, tools and packaging. The example1 and example2 projects are distributed separately in the three FRReact_front-v1.0-examples-part*.zip release assets; see DATA_NOTES.md."
}
$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $pkg "RELEASE_MANIFEST.json") -Encoding UTF8

if (-not $SkipSmoke) {
    Write-Host "5/6 Smoke test portable runtime"
    if ($SkipRuntime) {
        Write-Host "Runtime skipped; smoke test skipped."
    } else {
        $oldPythonPath = $env:PYTHONPATH
        $oldQt = $env:QT_QPA_PLATFORM
        $env:PYTHONPATH = $pkg
        $env:QT_QPA_PLATFORM = "offscreen"
        Push-Location $pkg
        try {
            & (Join-Path $pkg "runtime\python.exe") -B -c "import sys; print(sys.version); import numpy, scipy, skimage, PySide6, vtkmodules, pyvista; from frreact_workbench.gui.main_window import WorkbenchWindow; print('RUNTIME_SMOKE_OK')"
            if ($LASTEXITCODE -ne 0) { Fail "Portable runtime import smoke test failed." }
        } finally {
            Pop-Location
            $env:PYTHONPATH = $oldPythonPath
            $env:QT_QPA_PLATFORM = $oldQt
        }
    }
} else {
    Write-Host "5/6 Smoke test skipped by request."
}

Write-Host "6/6 Compress package"
Push-Location $stage
try {
    & tar.exe -a -c -f $zipPath FRReact_front
    if ($LASTEXITCODE -ne 0) { Fail "tar failed while creating ZIP." }
} finally {
    Pop-Location
}
$zipInfo = Get-Item -LiteralPath $zipPath
Write-Host ""
Write-Host "ZIP: $zipPath"
Write-Host "SIZE: $([math]::Round($zipInfo.Length / 1GB, 2)) GiB"
Write-Host "STAGE: $stage"
