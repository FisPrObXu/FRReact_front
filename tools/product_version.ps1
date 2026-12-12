function Get-FRReactProductVersion([string]$Root) {
    $file = Join-Path $Root "frreact_workbench\_version.py"
    $lines = @(Select-String -LiteralPath $file -Pattern '^PRODUCT_VERSION\s*=\s*"([0-9]+(?:\.[0-9]+)+)"\s*$')
    if ($lines.Count -ne 1) { throw "Expected exactly one PRODUCT_VERSION in $file" }
    return $lines[0].Matches[0].Groups[1].Value
}
