<#
.SYNOPSIS
    Script build & kiểm tra chất lượng cho dự án CSMS.

.DESCRIPTION
    Tự động dò Python / Node trong PATH hoặc trong runtime của DSH,
    sau đó chạy các bước kiểm tra tương ứng.

    Chạy được trên Windows PowerShell 5.1 và PowerShell 7 (pwsh),
    không yêu cầu cài sẵn Python, Node hay make.

.PARAMETER Task
    Tác vụ cần chạy: all (mặc định), backend, frontend, docker, verify, clean.

.EXAMPLE
    .\scripts\build.ps1
    .\scripts\build.ps1 frontend
    .\scripts\build.ps1 verify
#>

[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('all', 'backend', 'frontend', 'docker', 'verify', 'clean')]
    [string]$Task = 'all',

    [string]$PythonExe,
    [string]$NodeExe,
    [string]$PnpmScript
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$repoRoot = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $repoRoot 'backend'
$frontendDir = Join-Path $repoRoot 'frontend\app'
$venvDir = Join-Path $repoRoot '.venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'

$script:failures = @()

# --------------------------------------------------------------------------- #
# Tiện ích
# --------------------------------------------------------------------------- #
function Write-Step([string]$Message) {
    Write-Host ''
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Ok([string]$Message) {
    Write-Host "    [OK]   $Message" -ForegroundColor Green
}

function Write-Skip([string]$Message) {
    Write-Host "    [SKIP] $Message" -ForegroundColor Yellow
}

function Write-Fail([string]$Message) {
    Write-Host "    [FAIL] $Message" -ForegroundColor Red
    $script:failures += $Message
}

function Invoke-External {
    <# Chạy lệnh ngoài, trả về $true nếu exit code = 0. #>
    param(
        [Parameter(Mandatory)] [string]$FilePath,
        [string[]]$Arguments = @(),
        [string]$WorkingDirectory = $repoRoot
    )
    Push-Location $WorkingDirectory
    try {
        & $FilePath @Arguments
        return ($LASTEXITCODE -eq 0)
    }
    finally {
        Pop-Location
    }
}

# --------------------------------------------------------------------------- #
# Dò công cụ
# --------------------------------------------------------------------------- #
function Find-Python {
    $candidates = @()
    if ($PythonExe) { $candidates += $PythonExe }
    if (Test-Path $venvPython) { $candidates += $venvPython }

    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { $candidates += $cmd.Source }

    $dshPython = Join-Path $env:USERPROFILE '.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
    if (Test-Path $dshPython) { $candidates += $dshPython }

    # Shim Microsoft Store (WindowsApps\python.exe) in lỗi ra stderr -> bỏ qua hẳn
    $candidates = $candidates | Where-Object {
        $_ -and (Test-Path $_) -and ($_ -notmatch 'WindowsApps')
    }

    foreach ($candidate in $candidates) {
        $previous = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            $version = & $candidate --version 2>&1
            if ($LASTEXITCODE -eq 0 -and "$version" -match 'Python 3\.\d+') {
                $ErrorActionPreference = $previous
                return $candidate
            }
        }
        catch {
            # bỏ qua candidate này
        }
        finally {
            $ErrorActionPreference = $previous
        }
    }
    return $null
}

function Find-Node {
    if ($NodeExe -and (Test-Path $NodeExe)) { return $NodeExe }

    $cmd = Get-Command node -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    $dshNode = Join-Path $env:USERPROFILE '.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe'
    if (Test-Path $dshNode) { return $dshNode }
    return $null
}

function Find-Pnpm {
    if ($PnpmScript -and (Test-Path $PnpmScript)) { return $PnpmScript }

    $cmd = Get-Command pnpm -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    $dshPnpm = Join-Path $env:USERPROFILE '.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\pnpm\bin\pnpm.cjs'
    if (Test-Path $dshPnpm) { return $dshPnpm }
    return $null
}

function Test-Docker {
    $cmd = Get-Command docker -ErrorAction SilentlyContinue
    if (-not $cmd) { return $false }
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & docker info --format '{{.ServerVersion}}' *> $null
        return ($LASTEXITCODE -eq 0)
    }
    catch {
        return $false
    }
    finally {
        $ErrorActionPreference = $previous
    }
}

# --------------------------------------------------------------------------- #
# Tác vụ: Backend
# --------------------------------------------------------------------------- #
function Invoke-Backend {
    Write-Step 'BACKEND — cài dependencies & kiểm tra'

    $python = Find-Python
    if (-not $python) {
        Write-Fail 'Không tìm thấy Python nào chạy được (cần Python 3.10+).'
        return
    }
    $pyVersion = & $python --version 2>&1
    Write-Ok "Python: $python ($pyVersion)"

    # Tạo / tái sử dụng virtualenv
    if (-not (Test-Path $venvPython)) {
        Write-Host '    Đang tạo virtualenv .venv ...'
        if (-not (Invoke-External -FilePath $python -Arguments @('-m', 'venv', $venvDir) -WorkingDirectory $repoRoot)) {
            Write-Fail 'Tạo virtualenv thất bại.'
            return
        }
    }
    Write-Ok "virtualenv: $venvDir"

    $requirements = Join-Path $backendDir 'requirements.txt'
    Write-Host '    Đang cài dependencies (có thể mất 1-2 phút lần đầu) ...'
    $installed = Invoke-External -FilePath $venvPython -Arguments @(
        '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '-r', $requirements
    ) -WorkingDirectory $backendDir
    if ($installed) { Write-Ok 'pip install -r backend/requirements.txt' }
    else { Write-Fail 'pip install thất bại.'; return }

    # Biên dịch toàn bộ mã nguồn (bắt lỗi cú pháp)
    if (Invoke-External -FilePath $venvPython -Arguments @(
        '-m', 'compileall', '-q', (Join-Path $backendDir 'app')
    ) -WorkingDirectory $backendDir) {
        Write-Ok 'python -m compileall backend/app (cú pháp hợp lệ)'
    }
    else {
        Write-Fail 'Lỗi cú pháp Python trong backend/app.'
    }

    # Import app + đối chiếu OpenAPI
    # Dùng `-c` (không dùng file tạm) để Python lấy CWD = backend làm sys.path.
    $probe = "from app.main import app; spec = app.openapi(); paths = spec['paths']; " +
    "ops = sum(len(v) for v in paths.values()); " +
    "print('OPENAPI_PATHS=%d' % len(paths)); print('OPENAPI_OPS=%d' % ops)"
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        Push-Location $backendDir
        $out = & $venvPython -c $probe 2>&1
        $code = $LASTEXITCODE
        Pop-Location
    }
    finally {
        $ErrorActionPreference = $previous
    }
    if ($code -eq 0) {
        $summary = ($out | Where-Object { "$_" -match '^OPENAPI_' }) -join ', '
        Write-Ok "Import app.main + OpenAPI OK ($summary)"
    }
    else {
        $detail = ($out | Select-Object -Last 5) -join ' | '
        Write-Fail "Import app.main thất bại: $detail"
    }
}

# --------------------------------------------------------------------------- #
# Tác vụ: Frontend
# --------------------------------------------------------------------------- #
function Invoke-Frontend {
    Write-Step 'FRONTEND — cài dependencies, typecheck & build'

    $node = Find-Node
    if (-not $node) { Write-Fail 'Không tìm thấy Node.js.'; return }
    Write-Ok "Node: $node ($(& $node --version))"

    $nodeModules = Join-Path $frontendDir 'node_modules'
    if (-not (Test-Path $nodeModules)) {
        $pnpm = Find-Pnpm
        if ($pnpm) {
            Write-Host '    Đang cài dependencies bằng pnpm ...'
            if (-not (Invoke-External -FilePath $node -Arguments @($pnpm, 'install', '--no-frozen-lockfile') -WorkingDirectory $frontendDir)) {
                Write-Fail 'pnpm install thất bại.'
                return
            }
            Write-Ok 'pnpm install'
        }
        else {
            Write-Skip 'Chưa có node_modules và không tìm thấy pnpm. Hãy chạy `npm install` trong frontend/app.'
            return
        }
    }
    else {
        Write-Ok 'node_modules đã tồn tại'
    }

    $tsc = Join-Path $frontendDir 'node_modules\typescript\bin\tsc'
    if (Test-Path $tsc) {
        if (Invoke-External -FilePath $node -Arguments @($tsc, '-b') -WorkingDirectory $frontendDir) {
            Write-Ok 'tsc -b (TypeScript typecheck)'
        }
        else {
            Write-Fail 'TypeScript typecheck thất bại (tsc -b).'
        }
    }
    else { Write-Skip 'Không tìm thấy typescript/tsc.' }

    $vite = Join-Path $frontendDir 'node_modules\vite\bin\vite.js'
    if (Test-Path $vite) {
        if (Invoke-External -FilePath $node -Arguments @($vite, 'build') -WorkingDirectory $frontendDir) {
            Write-Ok 'vite build (production bundle)'
        }
        else {
            Write-Fail 'vite build thất bại.'
        }
    }
    else { Write-Skip 'Không tìm thấy vite.' }
}

# --------------------------------------------------------------------------- #
# Tác vụ: Docker
# --------------------------------------------------------------------------- #
function Invoke-Docker {
    Write-Step 'DOCKER — build & khởi động stack'

    if (-not (Test-Docker)) {
        Write-Skip 'Docker daemon không chạy hoặc chưa cài docker.'
        return
    }
    & docker --version
    & docker compose version

    if (-not (Test-Path (Join-Path $repoRoot '.env'))) {
        Copy-Item (Join-Path $repoRoot '.env.example') (Join-Path $repoRoot '.env')
        Write-Ok 'Đã tạo .env từ .env.example'
    }

    if (Invoke-External -FilePath 'docker' -Arguments @('compose', 'build')) {
        Write-Ok 'docker compose build'
    }
    else {
        Write-Fail 'docker compose build thất bại.'
        return
    }

    if (Invoke-External -FilePath 'docker' -Arguments @('compose', 'up', '-d')) {
        Write-Ok 'docker compose up -d'
        Write-Host ''
        Write-Host '    Chờ backend sẵn sàng (tối đa 60 giây) ...'
        $ready = $false
        for ($i = 1; $i -le 30; $i++) {
            try {
                $resp = Invoke-RestMethod -Uri 'http://localhost:8000/api/health' -TimeoutSec 3
                if ($resp.status -eq 'ok') { $ready = $true; break }
            }
            catch { Start-Sleep -Seconds 2 }
        }
        if ($ready) {
            Write-Ok 'GET /api/health -> {"status":"ok"}'
            Write-Host ''
            Write-Host '    Frontend : http://localhost:5173'
            Write-Host '    API docs : http://localhost:8000/api/docs'
        }
        else {
            Write-Fail 'Backend không trả lời /api/health sau 60 giây.'
        }
    }
    else {
        Write-Fail 'docker compose up -d thất bại.'
    }
}

# --------------------------------------------------------------------------- #
# Tác vụ: Verify (toàn bộ)
# --------------------------------------------------------------------------- #
function Invoke-Verify {
    Invoke-Backend
    Invoke-Frontend
    if (Test-Docker) { Invoke-Docker } else { Write-Step 'DOCKER — bỏ qua (daemon không chạy)' }
}

# --------------------------------------------------------------------------- #
# Tác vụ: Clean
# --------------------------------------------------------------------------- #
function Invoke-Clean {
    Write-Step 'CLEAN — xoá artefact build'
    $targets = @(
        (Join-Path $frontendDir 'dist'),
        (Join-Path $frontendDir 'node_modules'),
        (Join-Path $backendDir 'app\__pycache__'),
        $venvDir
    )
    foreach ($target in $targets) {
        if (Test-Path $target) {
            $resolved = (Resolve-Path $target).Path
            # Chỉ xoá bên trong repo này
            if ($resolved.StartsWith($repoRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
                Remove-Item -Recurse -Force -Path $resolved -ErrorAction SilentlyContinue
                Write-Ok "Đã xoá $resolved"
            }
        }
    }
    if (Test-Docker) {
        & docker compose down -v 2>$null
        Write-Ok 'docker compose down -v'
    }
}

# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
Write-Host '================================================================'
Write-Host ' CSMS — Build & Verify'
Write-Host " Repo: $repoRoot"
Write-Host '================================================================'

switch ($Task) {
    'all' { Invoke-Backend; Invoke-Frontend }
    'backend' { Invoke-Backend }
    'frontend' { Invoke-Frontend }
    'docker' { Invoke-Docker }
    'verify' { Invoke-Verify }
    'clean' { Invoke-Clean }
}

Write-Host ''
Write-Host '================================================================'
if ($script:failures.Count -eq 0) {
    Write-Host ' KẾT QUẢ: TẤT CẢ ĐỀU PASS' -ForegroundColor Green
    Write-Host '================================================================'
    exit 0
}
else {
    Write-Host " KẾT QUẢ: $($script:failures.Count) BƯỚC THẤT BẠI" -ForegroundColor Red
    $script:failures | ForEach-Object { Write-Host "   - $_" -ForegroundColor Red }
    Write-Host '================================================================'
    exit 1
}
