param(
    [string]$CometRoot = "",
    [string]$PackageRoot = "",
    [string]$BridgeRoot = "",
    [string]$InstanceId = ""
)
$ErrorActionPreference = "Stop"

if (-not $PackageRoot) {
    $PackageRoot = Split-Path -Parent (Split-Path -Parent $PSCommandPath)
}
$PackageRoot = [IO.Path]::GetFullPath($PackageRoot)
. (Join-Path $PSScriptRoot "product_version.ps1")
$productVersion = Get-FRReactProductVersion $PackageRoot

# PyInstaller 6 onedir stores code/data in _internal by default; also accept
# a contents-at-root build.  This keeps the optional bridge installer usable
# both from a source checkout and from the installed application.
$bundleRoot = $PackageRoot
if (-not (Test-Path -LiteralPath (Join-Path $bundleRoot "frreact_workbench\dragonfly\plugin"))) {
    $internal = Join-Path $PackageRoot "_internal"
    if (Test-Path -LiteralPath (Join-Path $internal "frreact_workbench\dragonfly\plugin")) {
        $bundleRoot = $internal
    }
}
$sourceDir = Join-Path $bundleRoot "frreact_workbench\dragonfly\plugin"
$sourceBridge = Join-Path $bundleRoot "frreact_workbench\dragonfly\frreact_dragonfly_bridge.py"
$pluginFiles = @("FRReactBridge.py", "mainform_frreact_bridge.py", "__init__.py")

if (-not (Test-Path -LiteralPath $sourceDir)) {
    throw "Plugin source directory not found: $sourceDir"
}
if (-not (Test-Path -LiteralPath $sourceBridge)) {
    throw "Bridge host not found: $sourceBridge"
}
foreach ($name in $pluginFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $sourceDir $name))) {
        throw "Plugin file not found: $(Join-Path $sourceDir $name)"
    }
}

if (-not $BridgeRoot) {
    $sourceExchange = Join-Path $PackageRoot "exports\dragonfly_bridge"
    if (Test-Path -LiteralPath $sourceExchange) {
        $BridgeRoot = $sourceExchange
    } elseif ($env:LOCALAPPDATA) {
        $BridgeRoot = Join-Path $env:LOCALAPPDATA "FRReact\FRReact_front\bridge\dragonfly_bridge"
    } else {
        $BridgeRoot = Join-Path $bundleRoot "exports\dragonfly_bridge"
    }
}
$BridgeRoot = [IO.Path]::GetFullPath($BridgeRoot)
if (-not (Test-Path -LiteralPath $BridgeRoot)) {
    New-Item -ItemType Directory -Path $BridgeRoot -Force | Out-Null
}
if (-not $InstanceId -and $env:LOCALAPPDATA) {
    $ownerPath = Join-Path $env:LOCALAPPDATA "FRReact\FRReact_front\state\install_owner.json"
    if (Test-Path -LiteralPath $ownerPath) {
        try {
            $owner = Get-Content -LiteralPath $ownerPath -Raw | ConvertFrom-Json
            if ($owner.install_instance_id) { $InstanceId = [string]$owner.install_instance_id }
        } catch { }
    }
}
if (-not $InstanceId) { $InstanceId = "manual-" + (Get-Date).ToString("yyyyMMddHHmmss") }
$installedAt = (Get-Date).ToString("o")

if (-not $CometRoot) {
    $CometRoot = Join-Path $env:LOCALAPPDATA "Comet"
}
if (-not (Test-Path -LiteralPath $CometRoot)) {
    throw "Dragonfly user profile directory not found: $CometRoot`nStart Dragonfly once, or pass -CometRoot explicitly."
}

$dragonflies = @(Get-ChildItem -LiteralPath $CometRoot -Directory -Filter "Dragonfly*" -ErrorAction SilentlyContinue)
if ($dragonflies.Count -eq 0) {
    throw "No Dragonfly* profile found under: $CometRoot`nStart Dragonfly once, then run this installer again."
}

Write-Host "FRReact_front v$productVersion plugin source: $sourceDir"
Write-Host "Bridge host:        $sourceBridge"
Write-Host "Bridge exchange:    $BridgeRoot"
Write-Host "Dragonfly profiles: $($dragonflies.Count)"
$installed = 0
$deployments = @()
foreach ($df in $dragonflies) {
    $pluginsRoot = Join-Path $df.FullName "pythonUserExtensions\Plugins"
    $dest = Join-Path $pluginsRoot "FRReactBridge"
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    $fileHashes = [ordered]@{}
    foreach ($name in $pluginFiles) {
        $target = Join-Path $dest $name
        Copy-Item -LiteralPath (Join-Path $sourceDir $name) -Destination $target -Force
        $fileHashes[$name] = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    $info = [ordered]@{
        plugin = "FRReact Native Bridge"
        plugin_folder = "FRReactBridge"
        platform = "FRReact"
        package_name = "frreact_workbench"
        product_version = $productVersion
        package_version = $productVersion
        installer_version = $productVersion
        plugin_version = $productVersion
        package_root = $PackageRoot
        bridge_script = $sourceBridge
        bridge_root = $BridgeRoot
        install_instance_id = $InstanceId
        installed_at = $installedAt
        installer = "tools/install_frreact_plugin.ps1"
    }
    $info | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dest "install_info.json") -Encoding UTF8
    $deployments += [ordered]@{
        profile = $df.Name
        plugin_dir = $dest
        files = $fileHashes
        package_root = $PackageRoot
        bridge_script = $sourceBridge
    }
    Write-Host "Installed: $dest"
    $installed++
}

# Ownership record for the uninstaller: only these exact plugin files are
# removed, and only while their hashes still match what this installer wrote.
$ownershipRoot = Split-Path -Parent $BridgeRoot
$manifestPath = Join-Path $ownershipRoot "bridge_install.json"
$manifest = [ordered]@{
    schema = "frreact.bridge_install/1"
    install_instance_id = $InstanceId
    product_version = $productVersion
    installed_at = $installedAt
    bridge_root = $BridgeRoot
    installer = $sourceBridge
    deployments = $deployments
}
$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding UTF8

$running = @(Get-Process -Name "Dragonfly" -ErrorAction SilentlyContinue)
if ($running.Count -gt 0) {
    Write-Host ""
    Write-Host "WARNING: Dragonfly is running. Close it completely and start it again"
    Write-Host "so that the newly installed plugin is loaded."
}
Write-Host ""
Write-Host "Installed plugin into $installed Dragonfly profile(s)."
Write-Host "Ownership record: $manifestPath"
Write-Host "Next: start Dragonfly -> Utilities -> FRReact Native Bridge."
exit 0
