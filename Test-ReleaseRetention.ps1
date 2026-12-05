$ErrorActionPreference = 'Stop'
$repo = Join-Path $env:TEMP ('notepad-retention-test-' + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path (Join-Path $repo 'artifacts') -Force
git -C $repo init -q
$helper = Join-Path $PSScriptRoot 'Release-Retention.ps1'
function Assert($Condition, $Message) { if (!$Condition) { throw $Message }; Write-Host "PASS: $Message" }
function Release([string]$Name, [switch]$Unvalidated, [string]$Content = "") {
    $path = Join-Path $repo "artifacts/$Name.zip"
    Set-Content -LiteralPath $path -Value $(if ($Content) { $Content } else { "Package $Name" })
    & $helper -RepositoryRoot $repo -Channel portable -Version $Name -ArtifactPaths $path -Validated:(!$Unvalidated)
    return $path
}
$one = Release 'one'
$two = Release 'two'
$null = Release 'failed' -Unvalidated
Assert (Test-Path $one) 'Failed/unvalidated builds do not prune previous releases'
$handle = [IO.File]::Open($one, 'Open', 'Read', 'Read')
try {
    $three = Release 'three'
    Assert (Test-Path $one) 'Locked older package is retained'
} finally { $handle.Dispose() }
$four = Release 'four'
Assert (!(Test-Path $one) -and !(Test-Path $two)) 'Unlocked old packages are removed on the next successful build'
Assert ((Test-Path $three) -and (Test-Path $four)) 'Current and previous successful releases survive'
$records = @(Get-ChildItem (Join-Path $repo 'artifacts/retained-releases/portable') -Directory)
Assert ($records.Count -eq 2) 'Only two successful snapshots remain'
# A shortcut reference protects an old package even while no process is running.
$shortcut = Join-Path ([Environment]::GetFolderPath('StartMenu')) ('retention-test-' + [guid]::NewGuid().ToString('N') + '.lnk')
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($shortcut); $link.TargetPath = $three; $link.Save()
try {
    $five = Release 'five'
    Assert (Test-Path $three) 'Shortcut-referenced packages are retained'
} finally { Remove-Item -LiteralPath $shortcut }
Add-Content -LiteralPath $four -Value 'User modification'
$six = Release 'six'
Assert (Test-Path $four) 'Changed release contents are retained'
Assert (!(Test-Path $three)) 'Former shortcut target is removed after the reference disappears'
# Same version/output name must preserve the previous bytes in its immutable snapshot.
$null = Release 'six' -Content 'Rebuilt six'
$last = @(Get-ChildItem (Join-Path $repo 'artifacts/retained-releases/portable') -Directory | Sort-Object Name -Descending | Select-Object -First 2)
Assert ($last.Count -eq 2 -and (Test-Path $six)) 'Repeated version retains two separate successful build snapshots'
Assert ((Get-Content (Join-Path $last[0].FullName '00-six.zip')) -eq 'Rebuilt six' -and (Get-Content (Join-Path $last[1].FullName '00-six.zip')) -eq 'Package six') 'Same-version rebuild preserves the previous bytes'
$outside = Join-Path $repo 'outside.zip'; Set-Content $outside 'Do not delete'
& $helper -RepositoryRoot $repo -Channel portable -Version outside -ArtifactPaths $outside -Validated
Assert (Test-Path $outside) 'Custom output outside artifacts is not managed or deleted'
$junction = Join-Path $repo 'artifacts/link'
$null = New-Item -ItemType Junction -Path $junction -Target (Split-Path $outside -Parent)
$rejected = $false
try { & $helper -RepositoryRoot $repo -Channel portable -Version junction -ArtifactPaths (Join-Path $junction 'outside.zip') -Validated } catch { $rejected = $true }
Assert $rejected 'Junction traversal is rejected'
Write-Host "Fixture retained for inspection: $repo"
