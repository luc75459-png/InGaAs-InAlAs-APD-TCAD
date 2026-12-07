param(
    [string]$PptxPath = "E:\大三\半导体\proj4\双电荷层InGaAs_InAlAs_APD_优化汇报.pptx",
    [string]$OutDir = "E:\大三\半导体\proj4\slides\previews"
)

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Remove-Item -Force "$OutDir\wps_slide_*.png" -ErrorAction SilentlyContinue

# Record pre-existing WPS/WPP/PowerPoint PIDs so we never touch user's unrelated windows
$preWps = @(Get-Process -Name wps,wpp,et,wpscloudsvr -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)

$app = $null
$pres = $null
$engine = "KWPP"

try {
    $app = New-Object -ComObject KWPP.Application
    # Keep hidden if supported; some WPS versions require DisplayAlerts=0
    try { $app.Visible = 0 } catch {}
    try { $app.DisplayAlerts = 0 } catch {}
    $pres = $app.Presentations.Open($PptxPath, $true, $false, $false)
    $count = $pres.Slides.Count
    Write-Output "WPS opened presentation ($count slides)."
    for ($i = 1; $i -le $count; $i++) {
        $fname = Join-Path $OutDir ("wps_slide_{0:D2}.png" -f $i)
        $pres.Slides.Item($i).Export($fname, "PNG", 1920, 1080)
    }
    Write-Output "Exported $count slides via WPS (KWPP.Application)."
}
catch {
    Write-Warning "KWPP.Application failed: $($_.Exception.Message)"
    $engine = "PowerPoint"
    if ($pres) { try { $pres.Close() } catch {} }
    if ($app) { try { $app.Quit() } catch {} }

    $prePpt = @(Get-Process -Name POWERPNT -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
    $app = New-Object -ComObject PowerPoint.Application
    $pres = $app.Presentations.Open($PptxPath, $true, $false, $false)
    $count = $pres.Slides.Count
    for ($i = 1; $i -le $count; $i++) {
        $fname = Join-Path $OutDir ("wps_slide_{0:D2}.png" -f $i)
        $pres.Slides.Item($i).Export($fname, "PNG", 1920, 1080)
    }
    Write-Output "Exported $count slides via PowerPoint fallback."
}
finally {
    if ($pres) {
        try { $pres.Close() } catch {}
        try { [void][System.Runtime.Interopservices.Marshal]::ReleaseComObject($pres) } catch {}
    }
    if ($app) {
        try { $app.Quit() } catch {}
        try { [void][System.Runtime.Interopservices.Marshal]::ReleaseComObject($app) } catch {}
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
    Start-Sleep -Milliseconds 500

    # Cleanly terminate any newly spawned WPS COM processes
    $postWps = Get-Process -Name wps,wpp -ErrorAction SilentlyContinue | Where-Object { $preWps -notcontains $_.Id }
    foreach ($p in $postWps) {
        try {
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
            Write-Output "Closed spawned WPS process PID=$($p.Id)"
        } catch {}
    }
    if ($engine -eq "PowerPoint" -and $prePpt -ne $null) {
        $postPpt = Get-Process -Name POWERPNT -ErrorAction SilentlyContinue | Where-Object { $prePpt -notcontains $_.Id }
        foreach ($p in $postPpt) {
            try { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } catch {}
        }
    }
}

Get-ChildItem $OutDir -Filter "wps_slide_*.png" | Sort-Object Name | Select-Object Name, Length | Format-Table -AutoSize
