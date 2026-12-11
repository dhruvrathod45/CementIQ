
$ErrorActionPreference = "Continue"

$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

$Report = Join-Path $Root "RELEASE-AUDIT.txt"
" CEMENTIQ RELEASE AUDIT - $(Get-Date)" | Set-Content $Report

function Check($Name, $Command) {
    "`n========== $Name ==========" | Tee-Object -FilePath $Report -Append
    try {
        $Result = Invoke-Expression $Command 2>&1
        $Result | Tee-Object -FilePath $Report -Append
    } catch {
        "ERROR: $_" | Tee-Object -FilePath $Report -Append
    }
}

Check "GIT STATUS" "git status"
Check "GIT BRANCH" "git branch --show-current"
Check "GIT REMOTE" "git remote -v"
Check "GIT IGNORE" "Get-Content .gitignore"
Check "DOCKER SERVICES" "docker compose ps -a"
Check "DOCKER CONFIG" "docker compose config --quiet"
Check "BACKEND TESTS" "docker compose exec -T backend pytest -q"
Check "FRONTEND TESTS" "docker compose exec -T frontend npm run test -- --run"
Check "FRONTEND BUILD" "docker compose exec -T frontend npm run build"
Check "BACKEND HEALTH" "Invoke-RestMethod http://localhost:8000/health | ConvertTo-Json -Depth 5"
Check "BACKEND READINESS" "Invoke-RestMethod http://localhost:8000/ready | ConvertTo-Json -Depth 5"
Check "FRONTEND HTTP" "Invoke-WebRequest http://localhost:5173 -UseBasicParsing | Select-Object StatusCode"
Check "POSTGRESQL" "docker compose exec -T postgres pg_isready"
Check "REDIS" "docker compose exec -T redis redis-cli ping"

"`nAUDIT FINISHED: $(Get-Date)" | Tee-Object -FilePath $Report -Append

Write-Host "`nAudit finished. Report saved to $Report" -ForegroundColor Green
