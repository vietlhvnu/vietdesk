# Dùng chung cho cai-cong-cu.ps1 và build-win.ps1: biến môi trường (chỉ trong tiến trình này) và chạy lệnh có hạn chót.
# Phiên bản theo .github/workflows/flutter-build.yml của RustDesk 1.5.5 (env dòng 17-75, job build-for-windows-flutter 185-633).

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object Text.UTF8Encoding $false

# Đổi thư mục làm việc bằng biến môi trường VIETDESK_GOC.
$GOC     = if ($env:VIETDESK_GOC) { $env:VIETDESK_GOC.TrimEnd('\') } else { 'D:\vd-build' }
$CC      = "$GOC\cong-cu"
$TAI     = "$CC\tai"
$LOGDIR  = "$GOC\log"
$SOJOB   = 8

$RUST_VER   = '1.75-x86_64-pc-windows-msvc'
$VCPKG_SHA  = '9e593bb18ea69cc5095e012465dcd675a822ed0d'
$TRIPLET    = 'x64-windows-static'

New-Item -ItemType Directory -Force $CC, $TAI, $LOGDIR, "$CC\appdata", "$CC\vcpkg-cache", "$CC\vcpkg-downloads", "$CC\vcpkg-registries" | Out-Null

$env:RUSTUP_HOME   = "$CC\rustup"
$env:CARGO_HOME    = "$CC\cargo"
$env:RUSTUP_TOOLCHAIN = $RUST_VER
$env:CARGO_BUILD_JOBS = "$SOJOB"
$env:CARGO_NET_GIT_FETCH_WITH_CLI = 'true'
$env:CARGO_TARGET_DIR = $null
$env:VCPKG_ROOT    = "$CC\vcpkg"
$env:VCPKG_DEFAULT_TRIPLET      = $TRIPLET
$env:VCPKG_DEFAULT_HOST_TRIPLET = $TRIPLET
$env:VCPKG_DEFAULT_BINARY_CACHE = "$CC\vcpkg-cache"
$env:VCPKG_DOWNLOADS            = "$CC\vcpkg-downloads"
$env:X_VCPKG_REGISTRIES_CACHE   = "$CC\vcpkg-registries"
$env:VCPKG_BINARY_SOURCES       = 'default'
$env:VCPKG_MAX_CONCURRENCY      = "$SOJOB"
$env:VCPKG_DISABLE_METRICS      = '1'
$env:LIBCLANG_PATH = "$CC\llvm\bin"
$env:PUB_CACHE     = "$CC\pub-cache"
$env:APPDATA       = "$CC\appdata"
$env:CI            = 'true'
$env:FLUTTER_SUPPRESS_ANALYTICS = 'true'
$env:CMAKE_BUILD_PARALLEL_LEVEL = "$SOJOB"
$env:PIP_CACHE_DIR = "$CC\pip-cache"
# đường dẫn dài trong git (chỉ cho tiến trình này, không sửa .gitconfig)
$env:GIT_CONFIG_COUNT = '1'
$env:GIT_CONFIG_KEY_0 = 'core.longpaths'
$env:GIT_CONFIG_VALUE_0 = 'true'
$env:PATH = "$CC\venv\Scripts;$CC\cargo\bin;$CC\flutter\bin;$CC\llvm\bin;$env:PATH"

# Ưu tiên thấp: tiến trình con kế thừa.
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'

# Chạy một lệnh cmd, ghi log riêng, có hạn chót (phút) và nhịp in ra mỗi 60 giây.
function Chay {
    param([string]$Ten, [string]$Lenh, [int]$HanPhut = 30, [string]$ThuMuc = $CC, [switch]$ChoPhepLoi)
    $bat = "$LOGDIR\$Ten.cmd"
    $log = "$LOGDIR\$Ten.log"
    Set-Content -Path $bat -Encoding Ascii -Value @('@echo off', "cd /d `"$ThuMuc`" || exit /b 97", $Lenh, 'exit /b %ERRORLEVEL%')
    Write-Host ("[{0:HH:mm:ss}] >> {1} (hạn {2} phút, log {3})" -f (Get-Date), $Ten, $HanPhut, $log)
    $bd = Get-Date
    $p = Start-Process cmd.exe -ArgumentList "/d /c `"`"$bat`" > `"$log`" 2>&1`"" -PassThru -NoNewWindow
    $null = $p.Handle
    while (-not $p.WaitForExit(60000)) {
        $phut = ((Get-Date) - $bd).TotalMinutes
        $cuoi = Get-Content $log -Tail 1 -ErrorAction SilentlyContinue
        Write-Host ("[{0:HH:mm:ss}]    .. {1} {2:N0} phút: {3}" -f (Get-Date), $Ten, $phut, $cuoi)
        if ($phut -ge $HanPhut) {
            taskkill.exe /T /F /PID $p.Id | Out-Null
            throw "$Ten : quá hạn $HanPhut phút, đã dừng. Log: $log"
        }
    }
    $rc = $p.ExitCode
    Write-Host ("[{0:HH:mm:ss}] << {1} exit {2} ({3:N1} phút)" -f (Get-Date), $Ten, $rc, ((Get-Date) - $bd).TotalMinutes)
    Remove-Item $bat -Force
    if ($rc -ne 0 -and -not $ChoPhepLoi) {
        Get-Content $log -Tail 30 | ForEach-Object { Write-Host "    $_" }
        throw "$Ten thất bại (exit $rc). Log: $log"
    }
    $script:MaThoat = $rc
}

function Kiem-Sha256 {
    param([string]$Tep, [string]$Ma)
    $co = (Get-FileHash $Tep -Algorithm SHA256).Hash
    if ($co -ne $Ma) { throw "SHA-256 không khớp: $Tep (mong $Ma, có $co)" }
}
