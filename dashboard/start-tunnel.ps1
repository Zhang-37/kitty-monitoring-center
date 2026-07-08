# Public tunnel for mobile QR scan
# Default: localtunnel (works on most campus networks)
# Optional: .\start-tunnel.ps1 -UseCloudflared

param([switch]$UseCloudflared)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$urlFile = Join-Path $root ".tunnel-url"
$publicFile = Join-Path $root "frontend\public\tunnel-url.txt"
$logFile = Join-Path $root "tunnel.log"
$toolsDir = Join-Path $root "tools"
$cfBin = Join-Path $toolsDir "cloudflared.exe"
$cfUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"

function Write-TunnelUrl([string]$MobileUrl) {
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [System.IO.File]::WriteAllText($urlFile, $MobileUrl, $utf8)
    [System.IO.File]::WriteAllText($publicFile, $MobileUrl, $utf8)
}

function Show-Ready([string]$MobileUrl, [string]$Provider) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "  Public URL ready! ($Provider)" -ForegroundColor Green
    Write-Host "  $MobileUrl" -ForegroundColor White
    Write-Host "  Dashboard -> [Scan QR] -> Refresh" -ForegroundColor Green
    if ($Provider -eq "localtunnel") {
        Write-Host "  NOTE: Phone first visit -> enter IP on page -> Continue" -ForegroundColor Yellow
    }
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
}

function Try-ExtractUrl([string]$Line) {
    if ($Line -match '(https://[a-z0-9-]+\.trycloudflare\.com)') { return $Matches[1] }
    if ($Line -match 'your url is:\s*(https://[^\s]+)') { return $Matches[1] }
    if ($Line -match '(https://[a-z0-9-]+\.loca\.lt)') { return $Matches[1] }
    return $null
}

function Read-LogTail([string]$Path, [ref]$Pos) {
    if (-not (Test-Path $Path)) { return @() }
    $all = @(Get-Content $Path -ErrorAction SilentlyContinue)
    if ($Pos.Value -ge $all.Count) { return @() }
    $new = $all[$Pos.Value..($all.Count - 1)]
    $Pos.Value = $all.Count
    return $new
}

function Wait-TunnelUrl {
    param(
        [System.Diagnostics.Process]$Proc,
        [string]$Provider,
        [bool]$RequireRegistered = $false,
        [int]$TimeoutSec = 120
    )
    $stdoutPos = 0
    $stderrPos = 0
    $pendingBase = $null
    $deadline = (Get-Date).AddSeconds($TimeoutSec)

    while (-not $Proc.HasExited -and (Get-Date) -lt $deadline) {
        foreach ($path in @($logFile, "${logFile}.err")) {
            $posRef = if ($path -eq $logFile) { [ref]$stdoutPos } else { [ref]$stderrPos }
            foreach ($line in (Read-LogTail $path $posRef)) {
                Write-Host $line
                $base = Try-ExtractUrl $line
                if ($base) { $pendingBase = $base }

                if ($RequireRegistered) {
                    if ($line -match 'Registered tunnel connection' -and $pendingBase) {
                        $mobile = "$pendingBase/mobile"
                        Write-TunnelUrl $mobile
                        Show-Ready $mobile $Provider
                        return $true
                    }
                } elseif ($base) {
                    $mobile = "$base/mobile"
                    Write-TunnelUrl $mobile
                    Show-Ready $mobile $Provider
                    return $true
                }
            }
        }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Start-LoggedProcess([string]$Exe, [string[]]$ProcessArgs) {
    Remove-Item $logFile, "${logFile}.err" -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 200
    if (-not (Test-Path $logFile)) {
        "" | Out-File -FilePath $logFile -Encoding utf8 -ErrorAction SilentlyContinue
    }
    return Start-Process -FilePath $Exe -ArgumentList $ProcessArgs `
        -RedirectStandardOutput $logFile -RedirectStandardError "${logFile}.err" `
        -NoNewWindow -PassThru
}

function Get-NpxPath() {
    $npxCmd = Get-Command npx.cmd -ErrorAction SilentlyContinue
    if ($npxCmd) { return $npxCmd.Source }
    $npxCmd2 = Get-Command npx -ErrorAction SilentlyContinue
    if ($npxCmd2) { return $npxCmd2.Source }
    return $null
}

function Get-CloudflaredPath() {
    $cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    if (Test-Path $cfBin) { return $cfBin }
    return $null
}

function Ensure-Cloudflared() {
    $existing = Get-CloudflaredPath
    if ($existing) { return $existing }
    Write-Host "[DOWNLOAD] cloudflared (~20MB)..." -ForegroundColor Yellow
    New-Item -Path $toolsDir -ItemType Directory -Force | Out-Null
    try {
        Invoke-WebRequest -Uri $cfUrl -OutFile $cfBin -UseBasicParsing
    } catch {
        Write-Host "[WARN] download failed: $($_.Exception.Message)" -ForegroundColor Yellow
        return $null
    }
    if (Test-Path $cfBin) { return $cfBin }
    return $null
}

function Run-Localtunnel() {
    $npx = Get-NpxPath
    if (-not $npx) {
        Write-Host "[ERROR] npx not found. Install Node.js 18+." -ForegroundColor Red
        return $false
    }
    Write-Host "[START] localtunnel -> http://127.0.0.1:5173" -ForegroundColor Cyan
    $proc = Start-LoggedProcess $npx @("--yes", "localtunnel", "--port", "5173")
    if (-not $proc) { return $false }
    $ok = Wait-TunnelUrl $proc "localtunnel" $false 90
    if (-not $ok) {
        Write-Host "[FAIL] localtunnel timeout. See tunnel.log" -ForegroundColor Red
        try { if (-not $proc.HasExited) { $proc.Kill() } } catch {}
        return $false
    }
    Write-Host "[RUNNING] Keep this window open. Ctrl+C to stop." -ForegroundColor Green
    while (-not $proc.HasExited) { Start-Sleep -Seconds 2 }
    return $true
}

function Run-Cloudflared() {
    $cf = Ensure-Cloudflared
    if (-not $cf) { return $false }
    Write-Host "[START] cloudflared HTTP2 -> http://127.0.0.1:5173" -ForegroundColor Cyan
    $proc = Start-LoggedProcess $cf @("tunnel", "--protocol", "http2", "--url", "http://127.0.0.1:5173")
    if (-not $proc) { return $false }
    $ok = Wait-TunnelUrl $proc "cloudflared" $true 120
    if (-not $ok) {
        Write-Host "[FAIL] cloudflared cannot connect (network/firewall)." -ForegroundColor Red
        try { if (-not $proc.HasExited) { $proc.Kill() } } catch {}
        return $false
    }
    Write-Host "[RUNNING] Keep this window open. Ctrl+C to stop." -ForegroundColor Green
    while (-not $proc.HasExited) { Start-Sleep -Seconds 2 }
    return $true
}

Write-Host "========================================"
Write-Host "  Kitty Monitor - Public Tunnel"
Write-Host "========================================"
Write-Host ""

$listening = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if (-not $listening) {
    Write-Host "[ERROR] Port 5173 not listening!" -ForegroundColor Red
    Write-Host "        Run start-all.bat first, then retry." -ForegroundColor Yellow
    exit 1
}

Remove-Item $urlFile, $publicFile -ErrorAction SilentlyContinue

if ($UseCloudflared) {
    if (Run-Cloudflared) { exit 0 }
    Write-Host "[WARN] cloudflared failed, trying localtunnel..." -ForegroundColor Yellow
    Write-Host ""
}

if (Run-Localtunnel) { exit 0 }

Write-Host "[ERROR] All tunnels failed." -ForegroundColor Red
Write-Host "        Check tunnel.log / tunnel.log.err in dashboard folder." -ForegroundColor Yellow
exit 1
