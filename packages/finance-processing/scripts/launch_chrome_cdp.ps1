param(
    [int]$Port = 9224,
    [string]$ProfilePath = (Join-Path $PSScriptRoot "..\runtime\chrome-profile")
)

$chromeCandidates = @(
    "$Env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "$Env:ProgramFiles(x86)\Google\Chrome\Application\chrome.exe",
    "$Env:LocalAppData\Google\Chrome\Application\chrome.exe"
)

$chrome = $chromeCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $chrome) {
    throw "Google Chrome was not found."
}

$ResolvedProfilePath = (New-Item -ItemType Directory -Force -Path $ProfilePath).FullName

Start-Process -FilePath $chrome -ArgumentList @(
    "--remote-debugging-port=$Port",
    "--user-data-dir=$ResolvedProfilePath",
    "--no-first-run",
    "--disable-popup-blocking"
) -WindowStyle Normal

Write-Output "Chrome started with CDP endpoint http://127.0.0.1:$Port"
Write-Output "Chrome profile: $ResolvedProfilePath"
Write-Output "If this profile is new, log in to Taobao Flash, JD Seconds, and Douyin Laike once before running exports."
