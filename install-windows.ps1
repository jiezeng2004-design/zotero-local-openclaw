$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = "$env:USERPROFILE\.openclaw\skills\zotero-local"
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item -Path "$src\*" -Destination $dest -Recurse -Force
Write-Host "Installed zotero-local skill to $dest"
Write-Host "Now run: openclaw skills check; openclaw skills info zotero-local"
