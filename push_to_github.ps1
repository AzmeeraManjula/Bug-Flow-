# Usage: .\push_to_github.ps1 -RepoUrl https://github.com/YOUR_USERNAME/BugFlow.git
param(
  [Parameter(Mandatory = $true)][string]$RepoUrl,
  [string]$Message = "Complete BugFlow with sprint planning, analytics and CI/CD (MIT License)"
)
$ErrorActionPreference = "Stop"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Git is not installed. Get it from https://git-scm.com/download/win" }
if (-not (Test-Path .git)) { git init }
git add .
git commit -m $Message
git branch -M main
if (git remote 2>$null | Select-String -Quiet "^origin$") { git remote set-url origin $RepoUrl } else { git remote add origin $RepoUrl }
git push -u origin main
Write-Host "Done. Open $RepoUrl"
