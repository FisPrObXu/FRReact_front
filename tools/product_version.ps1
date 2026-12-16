function Get-FRReactProductVersion([string]$Root) {
    $candidates = @(
        (Join-Path $Root "frreact_workbench\_version.py"),
        (Join-Path $Root "_internal\frreact_workbench\_version.py")
    )
    $file = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (-not $file) { throw "frreact_workbench/_version.py not found under $Root" }
    $lines = @(Select-String -LiteralPath $file -Pattern '^PRODUCT_VERSION\s*=\s*"([0-9]+(?:\.[0-9]+)+)"\s*$')
    if ($lines.Count -ne 1) { throw "Expected exactly one PRODUCT_VERSION in $file" }
    return $lines[0].Matches[0].Groups[1].Value
}
