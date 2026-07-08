$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path
$openclawDest = Join-Path $env:USERPROFILE ".openclaw\skills\zotero-local"
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE ".codex" }
$codexDest = Join-Path $codexHome "skills\zotero-local"

foreach ($dest in @($openclawDest, $codexDest)) {
  New-Item -ItemType Directory -Force $dest | Out-Null
  Copy-Item -Path "$src\*" -Destination $dest -Recurse -Force
}

Write-Host "Installed zotero-local skill to:"
Write-Host "- $openclawDest"
Write-Host "- $codexDest"
Write-Host "Optional checks: openclaw skills check; openclaw skills info zotero-local"
