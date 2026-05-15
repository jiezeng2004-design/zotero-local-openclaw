param(
  [Parameter(Mandatory=$true)] [string]$RepoUrl
)

$ErrorActionPreference = "Stop"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw "Git is not installed or not in PATH."
}

git init
git branch -M main
git add .
git commit -m "Initial release: zotero-local OpenClaw skill v0.1"
git remote add origin $RepoUrl
git push -u origin main
Write-Host "Published to $RepoUrl"
