# Vendored in each Notepad repository. Canonical copy: DevNotepads/Release-Retention.ps1.
# Only call after validation of a complete release. Unregistered legacy files are never guessed at.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$RepositoryRoot,
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_.-]+$')][string]$Channel,
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string[]]$ArtifactPaths,
    [string[]]$CleanupPaths = @(),
    [switch]$Validated,
    [string]$ValidationProject,
    [switch]$RunChecks
)
$ErrorActionPreference = 'Stop'
if (!$Validated -and $ValidationProject) {
    if ($RunChecks) { dotnet run --project $ValidationProject -c Release }
    else { dotnet test $ValidationProject -c Release --nologo }
    if ($LASTEXITCODE -ne 0) { throw 'Release validation failed; no previous release was removed.' }
    $Validated = $true
}
if (!$Validated) { Write-Warning 'Release not validated: retaining all previous releases.'; return }
if ($Channel -in @('.', '..')) { throw 'Invalid retention channel.' }
$root = [IO.Path]::GetFullPath($RepositoryRoot).TrimEnd('\','/')
$artifacts = Join-Path $root 'artifacts'
$retention = Join-Path $artifacts 'retained-releases'
foreach ($path in @($ArtifactPaths + $CleanupPaths)) {
    if (![IO.Path]::GetFullPath($path).StartsWith($artifacts + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        Write-Warning "Automatic retention skipped for custom output outside artifacts/: $path"
        return
    }
}

function Assert-SafePath([string]$Path) {
    $full = [IO.Path]::GetFullPath($Path)
    if (!$full.StartsWith($artifacts + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Retention only manages paths below $artifacts : $full"
    }
    $cursor = $full
    while ($cursor) {
        if ((Test-Path -LiteralPath $cursor) -and ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Retention refuses reparse points: $cursor"
        }
        $cursor = Split-Path -Parent $cursor
    }
    if (Test-Path -LiteralPath $full -PathType Container) {
        if (Get-ChildItem -LiteralPath $full -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) {
            throw "Retention refuses a directory containing reparse points: $full"
        }
    }
    return $full
}
function Get-Inventory([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force
    $files = if ($item.PSIsContainer) { @(Get-ChildItem -LiteralPath $Path -Recurse -File -Force) } else { @($item) }
    return @($files | Sort-Object FullName | ForEach-Object {
        [pscustomobject]@{Name=$_.FullName.Substring($Path.Length);Length=$_.Length;Hash=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash}
    })
}
function Get-References {
    # Failure to inspect any of these sources disables deletion, not packaging.
    $refs = [Collections.Generic.List[string]]::new()
    Get-CimInstance Win32_Process | Where-Object ProcessId -ne $PID | ForEach-Object { $refs.Add("$($_.ExecutablePath) $($_.CommandLine)") }
    Get-CimInstance Win32_Service | ForEach-Object { $refs.Add($_.PathName) }
    Get-ScheduledTask | ForEach-Object { foreach ($action in $_.Actions) {
        $a = $action | Select-Object Execute,Arguments,WorkingDirectory
        $refs.Add("$($a.Execute) $($a.Arguments) $($a.WorkingDirectory)")
    } }
    foreach ($process in Get-Process) {
        # Protected OS processes cannot load user release files. File locks are also checked below.
        try { foreach ($module in $process.Modules) { $refs.Add($module.FileName) } } catch {}
    }
    $shell = New-Object -ComObject WScript.Shell
    $folders = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('CommonDesktopDirectory'),
        [Environment]::GetFolderPath('StartMenu'), [Environment]::GetFolderPath('CommonStartMenu'),
        "$env:APPDATA\Microsoft\Internet Explorer\Quick Launch")
    foreach ($folder in $folders | Select-Object -Unique) {
        if (!$folder -or !(Test-Path -LiteralPath $folder)) { continue }
        foreach ($link in Get-ChildItem -LiteralPath $folder -Recurse -Filter *.lnk -File) {
            $s = $shell.CreateShortcut($link.FullName)
            $refs.Add("$($s.TargetPath) $($s.Arguments) $($s.WorkingDirectory)")
        }
    }
    foreach ($key in @('HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
        'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall')) {
        if (Test-Path $key) { Get-ChildItem $key | ForEach-Object {
            $p = Get-ItemProperty -LiteralPath $_.PSPath | Select-Object InstallLocation,InstallSource,UninstallString,DisplayIcon,DisplayVersion
            $refs.Add("$($p.InstallLocation) $($p.InstallSource) $($p.UninstallString) $($p.DisplayIcon)")
            # MSI repair can still need the original installer even though the app runs elsewhere.
            if ($p.InstallSource -and $p.DisplayVersion -and
                $p.InstallSource.StartsWith($artifacts, [StringComparison]::OrdinalIgnoreCase) -and
                (Test-Path -LiteralPath $p.InstallSource -PathType Container)) {
                Get-ChildItem -LiteralPath $p.InstallSource -File -Filter *.msi | Where-Object {
                    $_.Name -match ('(?<![\d.])' + [regex]::Escape($p.DisplayVersion) + '(?![\d.])')
                } | ForEach-Object { $refs.Add($_.FullName) }
            }
        } }
    }
    Get-AppxPackage | ForEach-Object { $refs.Add($_.InstallLocation) }
    return $refs
}
function Remove-IfUnused([string]$Path, $Expected, [string[]]$References) {
    if (!(Test-Path -LiteralPath $Path)) { return $true }
    try {
        $full = Assert-SafePath $Path
        foreach ($reference in $References) {
            if ($reference -and $reference.IndexOf($full, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                Write-Warning "Retaining referenced release: $full"; return $false
            }
        }
        $relative = $full.Substring($root.Length + 1).Replace('\','/')
        $tracked = @(& git -C $root ls-files -- $relative)
        if ($LASTEXITCODE -ne 0 -or $tracked.Count) { Write-Warning "Retaining unverified/tracked path: $full"; return $false }
        if ($null -ne $Expected) {
            $actual = ConvertTo-Json -InputObject @(Get-Inventory $full) -Compress
            if ($actual -ne (ConvertTo-Json -InputObject @($Expected) -Compress)) {
                Write-Warning "Retaining changed release (may contain user data): $full"; return $false
            }
        }
        $files = if (Test-Path -LiteralPath $full -PathType Container) { @(Get-ChildItem -LiteralPath $full -Recurse -File -Force) } else { @(Get-Item -LiteralPath $full) }
        foreach ($file in $files) {
            $stream = [IO.File]::Open($file.FullName, 'Open', 'Read', 'None')
            $stream.Dispose()
        }
        # Re-resolve immediately before recursive deletion. Never follow links or leave artifacts/.
        $full = Assert-SafePath $full
        Remove-Item -LiteralPath $full -Recurse -Force
        Write-Host "Removed superseded release: $full"
        return $true
    } catch { Write-Warning "Retaining $Path : $($_.Exception.Message)"; return $false }
}

$null = New-Item -ItemType Directory -Path $artifacts -Force
$null = Assert-SafePath $retention
$null = New-Item -ItemType Directory -Path $retention -Force
$lock = [IO.File]::Open((Join-Path $retention '.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
try {
    $channelRoot = Join-Path $retention $Channel
    $null = Assert-SafePath $channelRoot
    $null = New-Item -ItemType Directory -Path $channelRoot -Force
    $id = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffffffZ') + '-' + [guid]::NewGuid().ToString('N')
    $stage = Join-Path $channelRoot ('.pending-' + $id)
    $destination = Join-Path $channelRoot $id
    $null = New-Item -ItemType Directory -Path $stage
    $sources = @($ArtifactPaths + $CleanupPaths | ForEach-Object { [IO.Path]::GetFullPath($_).TrimEnd('\','/') } | Select-Object -Unique)
    # A parent inventory already covers its children. Deleting a child first would invalidate it.
    $sources = @($sources | Where-Object {
        $candidate = $_
        !@($sources | Where-Object { $candidate.StartsWith($_ + '\', [StringComparison]::OrdinalIgnoreCase) }).Count
    })
    $owned = @()
    foreach ($path in $sources) {
        $full = Assert-SafePath $path
        if ($full.StartsWith($retention + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Cannot register retention storage as a build output.' }
        $owned += [pscustomobject]@{Path=$full;Inventory=@(Get-Inventory $full)}
    }
    $index = 0
    foreach ($path in $ArtifactPaths) {
        $full = Assert-SafePath $path
        $name = '{0:D2}-{1}' -f $index++, (Split-Path -Leaf $full)
        $copy = Join-Path $stage $name
        Copy-Item -LiteralPath $full -Destination $copy -Recurse
        if ((ConvertTo-Json -InputObject @(Get-Inventory $full) -Compress) -ne (ConvertTo-Json -InputObject @(Get-Inventory $copy) -Compress)) {
            throw "Retained release verification failed: $full"
        }
    }
    $snapshotInventory = @(Get-Inventory $stage)
    $record = [pscustomobject]@{Schema=1;Version=$Version;Channel=$Channel;ValidatedAtUtc=[DateTime]::UtcNow.ToString('O');Owned=$owned;SnapshotInventory=$snapshotInventory}
    $record | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $stage 'release.json') -Encoding UTF8
    # A failed build or interrupted copy never becomes a successful retained release.
    Move-Item -LiteralPath $stage -Destination $destination
    Write-Host "Retained validated $Channel release $Version at $destination"
    try { $references = @(Get-References) } catch { Write-Warning "Cleanup skipped: reference inspection failed: $_"; return }
    $records = @(Get-ChildItem -LiteralPath $channelRoot -Directory | Where-Object Name -NotLike '.pending-*' | Sort-Object Name -Descending | ForEach-Object {
        $manifest = Join-Path $_.FullName 'release.json'
        $data = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
        if ($data.Schema -ne 1 -or $data.Channel -ne $Channel) { throw "Unknown retention manifest: $manifest" }
        [pscustomobject]@{Path=$_.FullName;Data=$data}
    })
    foreach ($kept in $records | Select-Object -First 2) {
        $actual = @(Get-Inventory $kept.Path | Where-Object Name -ne '\release.json')
        if ((ConvertTo-Json -InputObject $actual -Compress) -ne (ConvertTo-Json -InputObject @($kept.Data.SnapshotInventory) -Compress)) {
            Write-Warning "Cleanup skipped: retained release is changed or damaged: $($kept.Path)"; return
        }
    }
    $protected = @(Get-ChildItem -LiteralPath $retention -Directory | ForEach-Object {
        Get-ChildItem -LiteralPath $_.FullName -Directory | Where-Object Name -NotLike '.pending-*' | Sort-Object Name -Descending | Select-Object -First 2 | ForEach-Object {
            (Get-Content -LiteralPath (Join-Path $_.FullName 'release.json') -Raw | ConvertFrom-Json).Owned | ForEach-Object Path
        }
    })
    foreach ($old in $records | Select-Object -Skip 2) {
        $removed = $true
        foreach ($source in $old.Data.Owned) {
            $overlaps = @($protected | Where-Object { $_ -eq $source.Path -or $_.StartsWith($source.Path + '\',[StringComparison]::OrdinalIgnoreCase) -or $source.Path.StartsWith($_ + '\',[StringComparison]::OrdinalIgnoreCase) })
            if (!$overlaps.Count -and !(Remove-IfUnused $source.Path $source.Inventory $references)) { $removed = $false }
        }
        if ($removed) {
            # Include the manifest in the expected inventory; all other files must still match.
            $expected = @($old.Data.SnapshotInventory) + @([pscustomobject]@{Name='\release.json';Length=(Get-Item (Join-Path $old.Path 'release.json')).Length;Hash=(Get-FileHash (Join-Path $old.Path 'release.json')).Hash})
            $expected = @($expected | Sort-Object Name)
            $null = Remove-IfUnused $old.Path $expected $references
        }
    }
} finally { $lock.Dispose() }
