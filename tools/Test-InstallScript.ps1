#Requires -Version 7.5
<#
.SYNOPSIS
Tests the scripts in spikes/host-probe against stand-ins for SSMS and its installer. Installs nothing.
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
      string one = "{\"installationPath\":\"" + Path.Combine(root, "ssms app").Replace("\\", "\\\\") + "\",\"installationVersion\":\"22.13.1.0\",\"instanceId\":\"abc123\",\"isComplete\":" + (mode == "incomplete" ? "false}" : "true}");
      Console.WriteLine("[" + (mode == "none" ? "" : mode == "two" ? one + "," + one : one) + "]");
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
    string where = mode == "allusers" ? Path.Combine(root, "ssms app\\Common7\\IDE\\Extensions\\x1")
      : Path.Combine(mode != "everyday" && a.Contains("/rootSuffix:Exp") ? test : everyday, "Extensions\\x1");
    if (a.Any(x => x.StartsWith("/uninstall"))) {
      if (!Directory.Exists(where)) return 2003;
      if (mode != "stays" && mode != "late") Directory.Delete(where, true);
      if (mode == "touch") File.WriteAllText(Path.Combine(everyday, "settings.json"), "changed");
      return mode == "badcode" ? 1001 : 0;
    }
    if (mode == "nothing") return 0;
    Directory.CreateDirectory(where);
    File.WriteAllText(Path.Combine(where, "extension.vsixmanifest"), "<Identity Id=\"" + Environment.GetEnvironmentVariable("FAKE_ID") + "\"/>");
    return mode == "badcode" ? 1001 : 0;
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
    $setup = "$script:box\pd\Microsoft\VisualStudio\Packages\_Instances\abc123"
    $other = "$script:box\local\Microsoft\SSMS\22.0_abc123\Extensions\other"
    foreach ($folder in "$script:box\pf\Microsoft Visual Studio\Installer", "$ide\Extensions", "$script:box\roaming\Microsoft\SSMS",
        $setup, $other) { New-Item -ItemType Directory -Force $folder | Out-Null }
    Copy-Item "$root\console.exe" "$script:box\pf\Microsoft Visual Studio\Installer\vswhere.exe"
    foreach ($name in 'Ssms', 'VSIXInstaller') { Copy-Item "$root\window.exe" "$ide\$name.exe" }
    foreach ($file in "$script:box\local\Microsoft\SSMS\22.0_abc123\settings.json", "$script:box\roaming\Microsoft\SSMS\recent.dat",
        "$ide\Extensions\built-in.txt", "$setup\state.json") { Set-Content $file 'original' }
    (Get-Item "$script:box\roaming\Microsoft\SSMS\recent.dat").Attributes = 'Hidden'
    # Another extension, which must not be taken for the probe.
    Set-Content "$other\extension.vsixmanifest" '<Identity Id="Other"/>'
}

function Invoke-Step([string]$Mode, [string]$Step, [switch]$WhatIf, [string]$File = "$root\probe\Test-HostProbe.ps1", [string]$OutFile) {
    $values = $script:box, $Mode, $id, "$script:box\local", "$script:box\roaming", "$script:box\pd", "$script:box\pf"
    for ($i = 0; $i -lt $names.Count; $i++) { [Environment]::SetEnvironmentVariable($names[$i], $values[$i]) }
    # The state script takes a file instead of a step.
    $name, $value = if ($OutFile) { 'OutFile', $OutFile } else { 'Step', $Step }
    if ($WhatIf) {
        # Only a separate PowerShell shows the text of -WhatIf.
        $text = & pwsh -NoProfile -NonInteractive -File $File -Step $Step -WhatIf 2>&1 | Out-String
        $failed = $LASTEXITCODE -ne 0
    }
    else {
        # A clean session in this process, because starting PowerShell for every step takes much longer.
        $session = [powershell]::Create()
        $failed = $false
        try { $output = @($session.AddCommand($File).AddParameter($name, $value).Invoke()) }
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
    $state = Get-Content -Raw "$root\probe\Get-SsmsState.ps1"
    $other = $state.Replace('HKCU:\Software\Microsoft\SSMS', 'HKCU:\Software\QueryAnalyzerStandIn')
    if ($other -eq $state) { throw 'The registry key was not found in the state script, so this test needs an update.' }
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
    Write-Result 'install refreshes the extension list' ("$(Get-Call | Select-Object -Last 1)" -match '^ssms .*/UpdateConfiguration')
    Assert-Step 'install twice is refused' (Invoke-Step ok Install) $false 'already installed'
    $earlier = @(Get-Call).Count
    Assert-Step 'WhatIf describes the opening' (Invoke-Step ok Open -WhatIf) $true 'What if.*/log'
    Assert-Step 'WhatIf describes the removal' (Invoke-Step ok Remove -WhatIf) $true 'What if.*/uninstall'
    Write-Result 'WhatIf opens and removes nothing' (@(Get-Call).Count -eq $earlier)
    Assert-Step 'open' (Invoke-Step ok Open) $true 'Skip sign-in'
    $limit = [DateTime]::UtcNow.AddSeconds(15)
    while (("$(Get-Call | Select-Object -Last 1)" -notmatch '/log' -or (Get-StandIn)) -and [DateTime]::UtcNow -lt $limit) { Start-Sleep -Milliseconds 200 }
    Write-Result 'open refreshes the extension list first' (((Get-Call | Select-Object -Skip $earlier) -join ' ') -match '/UpdateConfiguration.*/log')
    Assert-Step 'remove leaves nothing behind' (Invoke-Step ok Remove) $true ' 0 are outside'
    $strays = @(Get-Call | Where-Object { $_ -notmatch '/rootSuffix:Exp|/RootSuffix \| Exp' })
    Write-Result 'every command names the test profile' (@(Get-Call).Count -ge 5 -and -not $strays) "$strays"
    $strays = @(Get-Call | Where-Object { $_ -match '^vsixinstaller' -and $_ -notmatch '/instanceIds:abc123' })
    Write-Result 'every installer command names the SSMS installation' (-not $strays) "$strays"

    Reset-Sandbox
    Assert-Step 'a missing SSMS is reported' (Invoke-Step none Install) $false 'found 0'
    # Remove, because the state script would stop Install as well.
    Assert-Step 'two SSMS installations are refused' (Invoke-Step two Remove) $false 'found 2'
    Assert-Step 'an incomplete SSMS installation is refused' (Invoke-Step incomplete Install) $false 'not complete'
    Write-Result 'nothing runs without one complete SSMS' (-not (Get-Call))

    Reset-Sandbox
    $open = Start-Process "$script:box\ssms app\Common7\IDE\Ssms.exe" '/stay' -PassThru
    Assert-Step 'install is refused while SSMS is open' (Invoke-Step ok Install) $false 'Close SSMS and its extension installer first'
    Assert-Step 'the state list is refused while SSMS is open' (Invoke-Step ok -File "$root\probe\Get-SsmsState.ps1" -OutFile "$script:box\state.txt") $false 'Close SSMS first'
    Write-Result 'nothing runs while SSMS is open' (-not (Get-Call))
    Stop-Process -InputObject $open -Force
    $open.WaitForExit(5000) | Out-Null
    $open = Start-Process "$script:box\ssms app\Common7\IDE\VSIXInstaller.exe" '/stay' -PassThru
    Assert-Step 'install is refused while the installer is open' (Invoke-Step ok Install) $false 'Close SSMS and its extension installer first'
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
    Assert-Step 'an install for all users is reported' (Invoke-Step allusers Install) $false 'outside the test profile, in: all users'
    Assert-Step 'remove shows the administrator command for all users' (Invoke-Step ok Remove) $false 'Nothing was removed.*/uninstall:QueryAnalyzer\S* /admin'

    Reset-Sandbox
    Assert-Step 'an exit code is reported although the files are there' (Invoke-Step badcode Install) $false 'not installed\. Installer exit code 1001'
    Assert-Step 'an exit code is reported although the files are gone' (Invoke-Step badcode Remove) $false 'not removed\. Installer exit code 1001'

    Reset-Sandbox
    Remove-Item -Recurse "$script:box\local\Microsoft"
    Assert-Step 'an account without SSMS profiles works' (Invoke-Step ok Install) $true 'Installed in'
    Assert-Step 'its new profile folder is reported' (Invoke-Step ok Remove) $true ' 1 are outside.*<= local missing'

    Reset-Sandbox
    Assert-Step 'a failed install can leave a folder' (Invoke-Step failleft Install) $false 'not installed'
    Assert-Step 'a second try keeps the first list' (Invoke-Step ok Install) $true 'Keeping the starting state'
    Assert-Step 'the leftover folder is reported' (Invoke-Step ok Remove) $true ' 1 are outside.*leftover folder'

    Reset-Sandbox
    $everyday = "$script:box\local\Microsoft\SSMS\22.0_abc123"
    New-Item -ItemType Directory "$everyday\closed" | Out-Null
    $held = @()
    try {
        # Held open, so no other program can read them. A denied permission would not stop an administrator who starts this
        # from Git Bash, as GitHub does. The last option is what Windows needs to open a folder.
        $held += [IO.File]::OpenHandle("$everyday\settings.json", 'Open', 'Read', 'None')
        $held += [IO.File]::OpenHandle("$everyday\closed", 'Open', 'Read', 'None', [IO.FileOptions]0x02000000)
        $null = Invoke-Step ok Install
        # Both lists name the file and the folder.
        Assert-Step 'an unreadable file and folder are reported' (Invoke-Step ok Remove) $true '4 entries could not be read'
    }
    finally { $held | ForEach-Object Dispose }

    Reset-Sandbox
    Assert-Step 'an installer that hands over is waited for' (Invoke-Step handover Install) $true 'Installed in'
    Assert-Step 'the exit code of the refresh is reported' (Invoke-Step refreshcode Remove) $true 'exit code 5'

    Reset-Sandbox
    $null = Invoke-Step ok Install
    Assert-Step 'a removal that leaves files is reported' (Invoke-Step stays Remove) $false 'was not removed'
    Assert-Step 'a change in the everyday profile is reported' (Invoke-Step touch Remove) $true 'are outside.*settings\.json'
    $kept = @(Get-Content "$script:box\local\QueryAnalyzerProbe\differences.txt" -ErrorAction SilentlyContinue)
    Write-Result 'the differences are kept in a file' ([bool]($kept -match 'settings\.json'))
    Assert-Step 'remove twice is refused' (Invoke-Step ok Remove) $false 'nothing can be compared'

    Reset-Sandbox
    $null = Invoke-Step ok Install
    $places = [ordered]@{ 'local\22.0_abc123\settings.json' = "$script:box\local\Microsoft\SSMS\22.0_abc123\settings.json"
        'roaming\recent.dat' = "$script:box\roaming\Microsoft\SSMS\recent.dat"
        'shared\built-in.txt' = "$script:box\ssms app\Common7\IDE\Extensions\built-in.txt"
        'setup\state.json' = "$script:box\pd\Microsoft\VisualStudio\Packages\_Instances\abc123\state.json" }
    foreach ($file in $places.Values) {
        # The same size, so only the hash or the date shows the change.
        $date = (Get-Item $file -Force).LastWriteTimeUtc.AddMinutes(1)
        Set-Content $file 'ORIGINAL' -Force
        (Get-Item $file -Force).LastWriteTimeUtc = $date
    }
    $changed = Invoke-Step ok Remove
    foreach ($place in $places.Keys) { Assert-Step "a change in $place is reported" $changed $true "are outside.*$([regex]::Escape($place))" }

    Reset-Sandbox
    # Only this case reads the registry: a key with subkeys that every Windows account has. The test never writes to it.
    Set-Content "$root\probe\Registry.ps1" $state.Replace('HKCU:\Software\Microsoft\SSMS', 'HKCU:\Control Panel')
    Assert-Step 'a state list is written' (Invoke-Step ok -File "$root\probe\Registry.ps1" -OutFile "$script:box\state.txt") $true 'lines written'
    $keys = @((Get-Content "$script:box\state.txt") -match '^registry\\')
    Write-Result 'it includes the registry with its subkeys' ([bool]($keys -match '\\Desktop \d+ [0-9A-F]{64}$'))
    # The name and the data of every value count, so one key must have exactly this hash.
    $key = Get-Item 'HKCU:\Control Panel\Mouse'
    $values = $key.GetValueNames() | Sort-Object | ForEach-Object { "$_=$($key.GetValue($_) -join ',')" }
    $hash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($values -join "`n")))
    Write-Result 'the values of a registry key count' ([bool]($keys -match "\\Mouse $($key.ValueCount) $hash$"))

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
