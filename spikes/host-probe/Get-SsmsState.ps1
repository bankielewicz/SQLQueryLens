#Requires -Version 7
# Writes a list of SSMS 22 files, folders and settings to compare before and after a test. Read-only except for the output file.
# It lists names, sizes, dates and hashes, never contents. Names can be private, so keep the output out of the repository.
param([Parameter(Mandatory)][string]$OutFile)
$ErrorActionPreference = 'Stop'

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$found = @(& $vswhere -all -products Microsoft.VisualStudio.Product.Ssms -version '[22.0,23.0)' -format json | ConvertFrom-Json)
if ($found.Count -ne 1) { throw "Expected one SSMS 22 installation and found $($found.Count)." }
$ssms = $found[0]
if (Get-Process Ssms -ErrorAction SilentlyContinue) { throw 'Close SSMS first, because it changes these files while it runs.' }

$lines = [Collections.Generic.List[string]]::new()
$lines.Add("SSMS $($ssms.installationVersion)")

function Add-Folder([string]$Label, [string]$Folder, [switch]$DateOnly) {
    if (-not (Test-Path -LiteralPath $Folder)) { $lines.Add("$Label missing"); return }
    $items = Get-ChildItem -LiteralPath $Folder -Recurse -Force -ErrorAction SilentlyContinue -ErrorVariable skipped
    foreach ($problem in $skipped) { $lines.Add("$Label unreadable $($problem.TargetObject)") }
    foreach ($file in $items) {
        if ($file.PSIsContainer) { $lines.Add("$Label\$($file.FullName.Substring($Folder.Length + 1)) folder"); continue }
        $mark = if ($DateOnly) { $file.LastWriteTimeUtc.ToString('o') }
            else { try { (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash } catch { 'unreadable' } }
        $lines.Add("$Label\$($file.FullName.Substring($Folder.Length + 1)) $($file.Length) $mark")
    }
}

# Every SSMS profile of this Windows user, including a separate test profile, and the folders the profiles share.
Add-Folder 'local' "$env:LOCALAPPDATA\Microsoft\SSMS"
Add-Folder 'roaming' "$env:APPDATA\Microsoft\SSMS"
# Extensions for all users, and the Visual Studio installer's record of this SSMS installation.
Add-Folder 'shared' (Join-Path $ssms.installationPath 'Common7\IDE\Extensions') -DateOnly
Add-Folder 'setup' "$env:ProgramData\Microsoft\VisualStudio\Packages\_Instances\$($ssms.instanceId)" -DateOnly

$root = 'HKCU:\Software\Microsoft\SSMS'
if (Test-Path $root) {
    foreach ($key in @(Get-Item $root) + @(Get-ChildItem $root -Recurse)) {
        $values = $key.GetValueNames() | Sort-Object | ForEach-Object { "$_=$($key.GetValue($_) -join ',')" }
        $hash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($values -join "`n")))
        $lines.Add("registry\$($key.Name.Substring($key.Name.IndexOf('\SSMS') + 5).TrimStart('\')) $($key.ValueCount) $hash")
    }
}
Set-Content -LiteralPath $OutFile -Value ($lines | Sort-Object)
"$($lines.Count) lines written to $OutFile"
