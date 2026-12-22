#Requires -Version 7
<#
.SYNOPSIS
Tests spikes/host-probe/Test-HostProbe.ps1 against stand-ins for SSMS and its installer. Installs nothing.
.DESCRIPTION
Run from anywhere: pwsh -NoProfile -File tools/Test-InstallScript.ps1
It builds two small programs in a new temporary folder and points the script at them. It needs no SSMS, but SSMS must be closed.
Exits 1 if a case fails.
#>
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$source = @'
using System; using System.Diagnostics; using System.IO; using System.Linq; using System.Threading;
class StandIn {
  static int Main(string[] a) {
    string path = Process.GetCurrentProcess().MainModule.FileName, me = Path.GetFileNameWithoutExtension(path).ToLower();
    string root = Environment.GetEnvironmentVariable("FAKE_ROOT"), mode = Environment.GetEnvironmentVariable("FAKE_MODE");
    if (me == "vswhere") {
      Console.WriteLine("[{\"installationPath\":\"" + Path.Combine(root, "ssms app").Replace("\\", "\\\\") + "\",\"installationVersion\":\"22.13.1.0\",\"instanceId\":\"abc123\",\"isComplete\":true}]");
      return 0;
    }
    if (a.Contains("/stay")) { Thread.Sleep(20000); return 0; }
    File.AppendAllText(Path.Combine(root, "calls.txt"), me + " | " + string.Join(" | ", a) + "\r\n");
    string profiles = Path.Combine(root, "local\\Microsoft\\SSMS"), everyday = Path.Combine(profiles, "22.0_abc123"), test = everyday + "Exp";
    if (me == "ssms") {
      // Like the real program, it uses the everyday profile unless it is told otherwise.
      int suffix = Array.IndexOf(a, "/RootSuffix");
      string profile = suffix >= 0 && suffix + 1 < a.Length && a[suffix + 1] == "Exp" ? test : everyday;
      string late = Path.Combine(test, "Extensions\\x1");
      if (mode == "late" && Directory.Exists(late)) Directory.Delete(late, true);
      Directory.CreateDirectory(profile); File.WriteAllText(Path.Combine(profile, "used.txt"), "x");
      return mode == "refreshcode" ? 5 : 0;
    }
    if (mode == "fail") return 1001;
    if (mode == "failleft") { Directory.CreateDirectory(Path.Combine(everyday, "leftover")); return 1001; }
    if (mode == "hang") { Thread.Sleep(20000); return 0; }
    if (mode == "handover" && !a.Contains("child")) {
      Process.Start(new ProcessStartInfo(path, string.Join(" ", a.Select(x => "\"" + x + "\"")) + " child") { UseShellExecute = false });
      return 0;
    }
    if (mode == "handover") Thread.Sleep(2500);
    string where = Path.Combine(mode != "everyday" && a.Contains("/rootSuffix:Exp") ? test : everyday, "Extensions\\x1");
    if (a.Any(x => x.StartsWith("/uninstall"))) {
      if (!Directory.Exists(where)) return 2003;
      if (mode != "stays" && mode != "late") Directory.Delete(where, true);
      if (mode == "touch") File.WriteAllText(Path.Combine(everyday, "settings.json"), "changed");
      return 0;
    }
    if (mode == "nothing") return 0;
    Directory.CreateDirectory(where);
    File.WriteAllText(Path.Combine(where, "extension.vsixmanifest"), "<Identity Id=\"" + Environment.GetEnvironmentVariable("FAKE_ID") + "\"/>");
    return 0;
  }
}
'@

$probe = Join-Path (Split-Path $PSScriptRoot) 'spikes\host-probe'
$root = Join-Path ([IO.Path]::GetTempPath()) "qa-install-tests-$([guid]::NewGuid().ToString('N'))"
$names = 'FAKE_ROOT', 'FAKE_MODE', 'FAKE_ID', 'LOCALAPPDATA', 'APPDATA', 'ProgramData', 'ProgramFiles(x86)'
$saved = @{}
foreach ($name in $names) { $saved[$name] = [Environment]::GetEnvironmentVariable($name) }
$script:passed = 0; $script:failed = 0; $script:count = 0; $script:box = ''

function Reset-Sandbox {
    # A new folder for each scenario, so nothing has to be cleaned up between them.
    $script:count++
    $script:box = Join-Path $root "box$script:count"
    $ide = "$script:box\ssms app\Common7\IDE"
    foreach ($folder in "$script:box\pf\Microsoft Visual Studio\Installer", "$ide\Extensions", "$script:box\roaming\Microsoft\SSMS",
        "$script:box\pd", "$script:box\local\Microsoft\SSMS\22.0_abc123\Extensions") { New-Item -ItemType Directory -Force $folder | Out-Null }
    Copy-Item "$root\console.exe" "$script:box\pf\Microsoft Visual Studio\Installer\vswhere.exe"
    foreach ($name in 'Ssms', 'VSIXInstaller') { Copy-Item "$root\window.exe" "$ide\$name.exe" }
    Set-Content "$script:box\local\Microsoft\SSMS\22.0_abc123\settings.json" 'original'
}

function Invoke-Step([string]$Mode, [string]$Step, [switch]$WhatIf, [string]$File = "$root\probe\Test-HostProbe.ps1") {
    $values = $script:box, $Mode, $id, "$script:box\local", "$script:box\roaming", "$script:box\pd", "$script:box\pf"
    for ($i = 0; $i -lt $names.Count; $i++) { [Environment]::SetEnvironmentVariable($names[$i], $values[$i]) }
    if ($WhatIf) {
        # Only a separate PowerShell shows the text of -WhatIf.
        $text = & pwsh -NoProfile -NonInteractive -File $File -Step $Step -WhatIf 2>&1 | Out-String
        $failed = $LASTEXITCODE -ne 0
    }
    else {
        # A clean session in this process, because starting PowerShell for every step takes much longer.
        $session = [powershell]::Create()
        $failed = $false
        try { $output = @($session.AddCommand($File).AddParameter('Step', $Step).Invoke()) }
        catch { $output = @($_.Exception.GetBaseException().Message); $failed = $true }
        $text = @($session.Streams.Information) + @($session.Streams.Warning) + $output | Out-String
        $session.Dispose()
    }
    [pscustomobject]@{ Failed = $failed; Text = $text -replace '\e\[[\d;]*m', '' -replace '\r?\n\s*\|?\s*', ' ' }
}

function Write-Result([string]$Name, [bool]$Good, [string]$Detail = '') {
    if ($Good) { $script:passed++; Write-Host "PASS $Name" } else { $script:failed++; Write-Host "FAIL $Name $Detail" }
}

function Assert-Step([string]$Name, $Result, [bool]$Succeeds, [string]$Pattern) {
    Write-Result $Name (($Result.Failed -ne $Succeeds) -and $Result.Text -match $Pattern) "[failed: $($Result.Failed)] $($Result.Text)"
}

function Get-Call { @(if (Test-Path "$script:box\calls.txt") { Get-Content "$script:box\calls.txt" }) }

function Get-StandIn { @(Get-Process Ssms, VSIXInstaller -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$root\*" }) }

if (Get-Process Ssms, VSIXInstaller -ErrorAction SilentlyContinue) { throw 'Close SSMS and its extension installer first. The script under test refuses to run beside them.' }
try {
    New-Item -ItemType Directory $root, "$root\probe\bin\Release\net48" | Out-Null
    # A copy without build output, plus an empty package. The stand-in installer does not read it.
    Copy-Item "$probe\*.ps1", "$probe\source.extension.vsixmanifest" "$root\probe"
    Set-Content "$root\probe\bin\Release\net48\QueryAnalyzer.HostProbe.vsix" 'stand-in'
    # The state list also reads the SSMS registry key. Point the copy at one that does not exist.
    $text = Get-Content -Raw "$root\probe\Get-SsmsState.ps1"
    $other = $text.Replace('HKCU:\Software\Microsoft\SSMS', 'HKCU:\Software\QueryAnalyzerStandIn')
    if ($other -eq $text) { throw 'The registry key was not found in the state script, so this test needs an update.' }
    Set-Content "$root\probe\Get-SsmsState.ps1" $other
    $id = ([xml](Get-Content -Raw "$root\probe\source.extension.vsixmanifest")).PackageManifest.Metadata.Identity.Id
    Set-Content "$root\StandIn.cs" $source
    foreach ($kind in @('exe', 'console'), @('winexe', 'window')) {
        $built = & "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo "/target:$($kind[0])" "/out:$root\$($kind[1]).exe" "$root\StandIn.cs"
        if ($LASTEXITCODE) { throw "The stand-in did not build. $built" }
    }

    Reset-Sandbox
    $first = Invoke-Step ok Install -WhatIf
    # Stop everything if the script did not find the stand-in, because it could then reach a real SSMS.
    if ($first.Text -notmatch 'everyday profile 22\.0_abc123,') { throw "The script did not use the stand-in. $($first.Text)" }
    Assert-Step 'WhatIf describes the install' $first $true 'What if'
    Write-Result 'WhatIf runs and writes nothing' (-not (Get-Call) -and -not (Test-Path "$script:box\local\QueryAnalyzerProbe"))
    Assert-Step 'open before install is refused' (Invoke-Step ok Open) $false 'Expected the probe only'
    Assert-Step 'install' (Invoke-Step ok Install) $true 'Installed in 22\.0_abc123Exp only'
    Assert-Step 'install twice is refused' (Invoke-Step ok Install) $false 'already installed'
    Assert-Step 'open' (Invoke-Step ok Open) $true 'Skip sign-in'
    $limit = [DateTime]::UtcNow.AddSeconds(15)
    while (("$(Get-Call | Select-Object -Last 1)" -notmatch '/log' -or (Get-StandIn)) -and [DateTime]::UtcNow -lt $limit) { Start-Sleep -Milliseconds 200 }
    Write-Result 'open refreshes the extension list first' (((Get-Call | Select-Object -Last 2) -join ' ') -match '/UpdateConfiguration.*/log')
    Assert-Step 'remove leaves nothing behind' (Invoke-Step ok Remove) $true ' 0 are outside'
    $strays = @(Get-Call | Where-Object { $_ -notmatch '/rootSuffix:Exp|/RootSuffix \| Exp' })
    Write-Result 'every command names the test profile' (@(Get-Call).Count -ge 5 -and -not $strays) "$strays"

    Reset-Sandbox
    $open = Start-Process "$script:box\ssms app\Common7\IDE\Ssms.exe" '/stay' -PassThru
    Assert-Step 'install is refused while SSMS is open' (Invoke-Step ok Install) $false 'Close SSMS and its extension installer first'
    Write-Result 'nothing runs while SSMS is open' (-not (Get-Call))
    Stop-Process -InputObject $open -Force
    $open.WaitForExit(5000) | Out-Null

    Reset-Sandbox
    Assert-Step 'a failed installer is reported' (Invoke-Step fail Install) $false 'not installed\. Installer exit code 1001'
    Write-Result 'a failed installer stops the step' (-not ((Get-Call) -match '^ssms'))
    Assert-Step 'install again after a failure' (Invoke-Step ok Install) $true 'Installed in'

    Reset-Sandbox
    Assert-Step 'an installer that does nothing is reported' (Invoke-Step nothing Install) $false 'not installed'

    Reset-Sandbox
    Assert-Step 'an install in the everyday profile is reported' (Invoke-Step everyday Install) $false 'outside the test profile'
    Write-Result 'an install in the everyday profile stops the step' (-not ((Get-Call) -match '^ssms'))
    Assert-Step 'open refuses the everyday profile' (Invoke-Step ok Open) $false 'Expected the probe only'
    Assert-Step 'remove leaves the everyday profile alone and shows the command' (Invoke-Step ok Remove) $false 'are outside.*Nothing was removed.*/uninstall:QueryAnalyzer'
    Remove-Item -Recurse "$script:box\local\Microsoft\SSMS\22.0_abc123\Extensions\x1"
    Assert-Step 'compare after removing it by hand' (Invoke-Step ok Remove) $true ' 0 are outside'

    Reset-Sandbox
    Assert-Step 'a failed install can leave a folder' (Invoke-Step failleft Install) $false 'not installed'
    Assert-Step 'a second try keeps the first list' (Invoke-Step ok Install) $true 'Keeping the starting state'
    Assert-Step 'the leftover folder is reported' (Invoke-Step ok Remove) $true ' 1 are outside.*leftover folder'

    Reset-Sandbox
    $lock = [IO.File]::Open("$script:box\local\Microsoft\SSMS\22.0_abc123\settings.json", 'Open', 'Read', 'None')
    try {
        $null = Invoke-Step ok Install
        Assert-Step 'an unreadable file is reported' (Invoke-Step ok Remove) $true 'could not be read'
    }
    finally { $lock.Dispose() }

    Reset-Sandbox
    Assert-Step 'an installer that hands over is waited for' (Invoke-Step handover Install) $true 'Installed in'
    Assert-Step 'the exit code of the refresh is reported' (Invoke-Step refreshcode Remove) $true 'exit code 5'

    Reset-Sandbox
    $null = Invoke-Step ok Install
    Assert-Step 'a removal that leaves files is reported' (Invoke-Step stays Remove) $false 'was not removed'
    Assert-Step 'a change in the everyday profile is reported' (Invoke-Step touch Remove) $true 'are outside.*settings\.json'
    Assert-Step 'remove twice is refused' (Invoke-Step ok Remove) $false 'nothing can be compared'

    Reset-Sandbox
    $null = Invoke-Step ok Install
    Assert-Step 'files that go at the refresh count as removed' (Invoke-Step late Remove) $true ' 0 are outside'

    Reset-Sandbox
    Assert-Step 'remove without a starting state is refused' (Invoke-Step ok Remove) $false 'nothing can be compared'

    Reset-Sandbox
    $text = Get-Content -Raw "$root\probe\Test-HostProbe.ps1"
    $short = $text.Replace('+ $vsix) 15', '+ $vsix) 0')
    if ($short -eq $text) { throw 'The time limit was not found in the script, so its test needs an update.' }
    Set-Content "$root\probe\Short.ps1" $short
    Assert-Step 'an installer that stays open is reported' (Invoke-Step hang Install -File "$root\probe\Short.ps1") $false 'still open after'
}
finally {
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    # Only the stand-ins, which run from the temporary folder of this test.
    foreach ($process in Get-StandIn) { Stop-Process -InputObject $process -Force; $process.WaitForExit(5000) | Out-Null }
    if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue }
}
Write-Host "$script:passed passed, $script:failed failed"
exit [int]($script:failed -gt 0)
