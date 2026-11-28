<#
  Освобождение видеопамяти NVIDIA для локальной модели qwen (Ollama).

  Что делает (по ключам):
    без ключей  — только показывает, какие процессы и сколько видеопамяти занимают (ничего не меняет);
    -Apply      — назначает Edge WebView2 (msedgewebview2.exe, все установленные версии) встроенную
                  видеокарту Intel: настройка Windows «Графика → энергосбережение» для этой программы
                  (реестр HKCU\Software\Microsoft\DirectX\UserGpuPreferences, только для текущего
                  пользователя). Действует для новых процессов WebView2;
    -StopNow    — вместе с -Apply: закрывает работающие процессы WebView2, чтобы они перезапустились
                  уже на Intel. Их запускают панель поиска Windows, виджеты и другие программы —
                  они откроют WebView2 заново при следующем обращении;
    -Undo       — убирает эти назначения (возвращает выбор видеокарты Windows).

  WebView2 НЕ удаляется и не отключается: без него перестанут работать поиск в меню «Пуск»,
  виджеты и многие программы. Скрипт меняет только то, на какой видеокарте он рисует.

  Замер 28.11.2026: WebView2 (панель поиска) занимал на Quadro T1000 около 21 МБ, все программы
  вместе — около 0,13 ГБ; основную часть видеопамяти (около 3,8 ГБ) занимает сама Ollama
  (слои модели и её рабочие буферы). Выигрыш от скрипта — доли слоя модели.

  После обновления WebView2 (новая папка версии) настройку нужно применить снова: -Apply.
  Запуск:  powershell -ExecutionPolicy Bypass -File tools\gpu-free.ps1 [-Apply [-StopNow] | -Undo]
#>
param([switch]$Apply, [switch]$StopNow, [switch]$Undo)

$ErrorActionPreference = 'Stop'
$prefKey = 'HKCU:\Software\Microsoft\DirectX\UserGpuPreferences'
# Папки установки WebView2: общая (Program Files (x86)) и в профиле пользователя.
$roots = @("${env:ProgramFiles(x86)}\Microsoft\EdgeWebView\Application", "$env:LOCALAPPDATA\Microsoft\EdgeWebView\Application")

# Находит все установленные копии msedgewebview2.exe (по одной на версию).
function Get-WebViewExe {
    foreach ($r in $roots) {
        if (Test-Path $r) { Get-ChildItem -Path $r -Filter msedgewebview2.exe -Recurse -ErrorAction SilentlyContinue | ForEach-Object FullName }
    }
}

# Печатает процессы, занимающие выделенную видеопамять, по убыванию (счётчик Windows «GPU Process Memory»).
# Показывает все видеокарты вместе; на ноутбуке с NVIDIA почти всё здесь — память NVIDIA.
function Show-GpuUsage {
    Write-Output "Dedicated video memory by process:"
    (Get-Counter '\GPU Process Memory(*)\Dedicated Usage').CounterSamples |
        Where-Object { $_.CookedValue -gt 1MB } |
        ForEach-Object {
            $procId = [int]($_.InstanceName -replace '^pid_(\d+)_.*', '$1')
            [pscustomobject]@{ MB = [int]($_.CookedValue / 1MB); Pid = $procId; Name = (Get-Process -Id $procId -ErrorAction SilentlyContinue).ProcessName }
        } | Sort-Object MB -Descending | Format-Table -AutoSize | Out-String | Write-Output
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($smi) { Write-Output ("NVIDIA total: " + (& nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader)) }
}

if ($Undo) {
    foreach ($exe in Get-WebViewExe) {
        if ((Get-ItemProperty -Path $prefKey -ErrorAction SilentlyContinue).PSObject.Properties.Name -contains $exe) {
            Remove-ItemProperty -Path $prefKey -Name $exe
            Write-Output "removed GPU preference: $exe"
        }
    }
    exit 0
}

if ($Apply) {
    if (-not (Test-Path $prefKey)) { New-Item -Path $prefKey -Force | Out-Null }
    $found = @(Get-WebViewExe)
    if (-not $found) { Write-Output 'Edge WebView2 is not found.'; exit 1 }
    foreach ($exe in $found) {
        # GpuPreference=1 — «энергосбережение»: встроенная видеокарта Intel.
        Set-ItemProperty -Path $prefKey -Name $exe -Value 'GpuPreference=1;'
        Write-Output "power-saving GPU (Intel) for: $exe"
    }
    if ($StopNow) {
        $procs = @(Get-Process msedgewebview2 -ErrorAction SilentlyContinue)
        $procs | Stop-Process -Force -ErrorAction SilentlyContinue
        Write-Output ("stopped WebView2 processes: " + $procs.Count + " (they restart on the next use)")
        Start-Sleep -Seconds 2
    } else {
        Write-Output 'Running WebView2 processes keep the old GPU until they restart (or run with -StopNow).'
    }
}

Show-GpuUsage
