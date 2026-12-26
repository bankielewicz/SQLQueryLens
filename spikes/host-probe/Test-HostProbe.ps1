#Requires -Version 7
<#
.SYNOPSIS
Runs one step of the host probe test in a separate SSMS profile named Exp. Stops at the first problem.
.DESCRIPTION
Install  Records the starting state, installs, refreshes the extension list and confirms where the probe landed.
Open     Refreshes the extension list and starts SSMS in the separate profile.
Remove   Uninstalls, refreshes, records the state again and lists the differences, even if the removal failed.
Add -WhatIf to see the commands without running anything. The owner of the PC approves each install.
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][ValidateSet('Install', 'Open', 'Remove')][string]$Step,
    [string]$StateFolder = (Join-Path $env:LOCALAPPDATA 'QueryAnalyzerProbe')
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$found = @(& $vswhere -all -products Microsoft.VisualStudio.Product.Ssms -version '[22.0,23.0)' -format json | ConvertFrom-Json)
if ($found.Count -ne 1) { throw "Expected one SSMS 22 installation and found $($found.Count)." }
$ssms = $found[0]
if (-not $ssms.isComplete) { throw 'The SSMS installation is not complete. Repair it first.' }
if (Get-Process Ssms, VSIXInstaller -ErrorAction SilentlyContinue) { throw 'Close SSMS and its extension installer first.' }

$ide = Join-Path $ssms.installationPath 'Common7\IDE'
$everyday = "22.0_$($ssms.instanceId)"
$id = ([xml](Get-Content -Raw (Join-Path $PSScriptRoot 'source.extension.vsixmanifest'))).PackageManifest.Metadata.Identity.Id
$before = Join-Path $StateFolder 'before.txt'
$after = Join-Path $StateFolder 'after.txt'
$differences = Join-Path $StateFolder 'differences.txt'

function Find-Probe {
    # Names of the places that hold the probe: a profile folder, or "all users".
    $profiles = "$env:LOCALAPPDATA\Microsoft\SSMS"
    # An account that has never started SSMS has no such folder.
    $places = @(if (Test-Path -LiteralPath $profiles) {
        Get-ChildItem -LiteralPath $profiles -Directory -Filter "$everyday*" |
            ForEach-Object { [pscustomobject]@{ Name = $_.Name; Folder = Join-Path $_.FullName 'Extensions' } }
    })
    $places += [pscustomobject]@{ Name = 'all users'; Folder = Join-Path $ide 'Extensions' }
    foreach ($place in $places) {
        if ((Test-Path -LiteralPath $place.Folder) -and
            (Get-ChildItem -LiteralPath $place.Folder -Recurse -File -Filter extension.vsixmanifest |
                Select-String -SimpleMatch $id -List)) { $place.Name }
    }
}

function Invoke-Program([string]$Name, [string[]]$Arguments, [int]$Minutes) {
    # These are window programs, so PowerShell would not wait for them by itself. Returns the exit code.
    $info = [Diagnostics.ProcessStartInfo]::new((Join-Path $ide $Name))
    foreach ($argument in $Arguments) { $info.ArgumentList.Add($argument) }
    Write-Host "Running $Name $($Arguments -join ' ')"
    $process = [Diagnostics.Process]::Start($info)
    $limit = [DateTime]::UtcNow.AddMinutes($Minutes)
    # The installer may hand over to a second copy of itself.
    while (-not $process.HasExited -or ($Name -eq 'VSIXInstaller.exe' -and (Get-Process VSIXInstaller -ErrorAction SilentlyContinue))) {
        if ([DateTime]::UtcNow -gt $limit) { throw "$Name is still open after $Minutes minutes. Finish or close it yourself, then check the state." }
        Start-Sleep -Milliseconds 500
    }
    $process.ExitCode
}

function Update-ExtensionList {
    $code = Invoke-Program 'Ssms.exe' @('/UpdateConfiguration', '/RootSuffix', 'Exp') 5
    if ($code -ne 0) { Write-Warning "The refresh ended with exit code $code. Record this." }
}

$scope = @("/instanceIds:$($ssms.instanceId)", '/rootSuffix:Exp')
Write-Host "SSMS $($ssms.installationVersion), everyday profile $everyday, test profile ${everyday}Exp"

switch ($Step) {
    'Install' {
        $vsix = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'bin\Release\net48\QueryAnalyzer.HostProbe.vsix')).Path
        $places = @(Find-Probe)
        if ($places) { throw "The probe is already installed in: $($places -join ', '). Remove it first." }
        if (-not $PSCmdlet.ShouldProcess("VSIXInstaller.exe $scope $vsix, then Ssms.exe /UpdateConfiguration /RootSuffix Exp", 'Record the state and run')) { return }
        New-Item -ItemType Directory -Force $StateFolder | Out-Null
        # After a failed attempt, a new list would hide what that attempt left behind.
        if (Test-Path -LiteralPath $before) { Write-Host "Keeping the starting state recorded $((Get-Item -LiteralPath $before).LastWriteTime)." }
        else { & (Join-Path $PSScriptRoot 'Get-SsmsState.ps1') -OutFile $before }
        $code = Invoke-Program 'VSIXInstaller.exe' ($scope + $vsix) 15
        $places = @(Find-Probe)
        if ($places | Where-Object { $_ -ne "${everyday}Exp" }) { throw "The probe is outside the test profile, in: $($places -join ', '). Do not start SSMS. Ask the owner, then run -Step Remove for the next step." }
        if ($code -ne 0 -or -not $places) { throw "The probe is not installed. Installer exit code $code. See the newest %TEMP%\dd_VSIXInstaller_*.log." }
        Update-ExtensionList
        Write-Host "Installed in ${everyday}Exp only. Next: -Step Open"
    }
    'Open' {
        $places = @(Find-Probe)
        if ("$places" -ne "${everyday}Exp") { throw "Expected the probe only in ${everyday}Exp and found it in: $(if ($places) { $places -join ', ' } else { 'no profile' })." }
        if (-not $PSCmdlet.ShouldProcess('Ssms.exe /UpdateConfiguration /RootSuffix Exp, then Ssms.exe /RootSuffix Exp /log', 'Run')) { return }
        # Repeated here in case Install stopped before its own refresh.
        Update-ExtensionList
        $info = [Diagnostics.ProcessStartInfo]::new((Join-Path $ide 'Ssms.exe'))
        foreach ($argument in '/RootSuffix', 'Exp', '/log') { $info.ArgumentList.Add($argument) }
        [Diagnostics.Process]::Start($info) | Out-Null
        Write-Host 'Skip sign-in, settings import and the connection dialog. Work through the checks, close SSMS, then run -Step Remove.'
    }
    'Remove' {
        $places = @(Find-Probe)
        $misplaced = @($places | Where-Object { $_ -ne "${everyday}Exp" })
        if (-not $PSCmdlet.ShouldProcess("VSIXInstaller.exe $scope /uninstall:$id, then Ssms.exe /UpdateConfiguration /RootSuffix Exp", 'Run')) { return }
        $problem = $null
        if ($misplaced) {
            $problem = "The probe is outside the test profile, in: $($misplaced -join ', '). Nothing was removed. With the owner's approval, run: " +
                "& '$ide\VSIXInstaller.exe' /instanceIds:$($ssms.instanceId) /uninstall:$id$(if ($misplaced -contains 'all users') { ' /admin' }) and then -Step Remove again."
        }
        elseif ($places) {
            $code = Invoke-Program 'VSIXInstaller.exe' ($scope + "/uninstall:$id") 15
            # The files may go only at the refresh, so look for them afterwards.
            Update-ExtensionList
            if ($code -ne 0 -or @(Find-Probe)) { $problem = "The probe was not removed. Installer exit code $code. See the newest %TEMP%\dd_VSIXInstaller_*.log." }
        }
        else { Write-Warning 'The probe is not installed. Only the comparison will run.' }
        # Compare even after a failed removal, because the list then shows what is left.
        if (Test-Path -LiteralPath $before) {
            & (Join-Path $PSScriptRoot 'Get-SsmsState.ps1') -OutFile $after
            $changes = @(Compare-Object (Get-Content -LiteralPath $before) (Get-Content -LiteralPath $after) |
                Sort-Object InputObject | ForEach-Object { "$($_.SideIndicator) $($_.InputObject)" })
            Set-Content -LiteralPath $differences -Value $changes
            $outside = @($changes | Where-Object { $_ -notmatch "^.. (local|roaming|registry)\\$([regex]::Escape($everyday))Exp" })
            Write-Host "$($changes.Count) differences written to $differences. $($outside.Count) are outside the test profile:"
            $outside
            $unread = @(Select-String -LiteralPath $before, $after -Pattern ' unreadable').Count
            if ($unread) { Write-Warning "$unread entries could not be read, so changes in them would not show. Search both lists for 'unreadable'." }
        }
        elseif (-not $problem) { $problem = "There is no $before, so nothing can be compared." }
        if ($problem) { throw $problem }
        Move-Item -LiteralPath $before -Destination (Join-Path $StateFolder 'before-finished.txt') -Force
    }
}
