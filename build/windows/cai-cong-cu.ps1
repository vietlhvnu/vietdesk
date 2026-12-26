# Cài toolchain build Windows vào D:\vd-build\cong-cu. Không cần admin, không sửa PATH hệ thống. Chạy lại thì bỏ qua phần đã xong.
#   powershell -NoProfile -ExecutionPolicy Bypass -File cai-cong-cu.ps1
. "$PSScriptRoot\moi-truong.ps1"

$PYTHON = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
$7Z     = "$env:ProgramFiles\7-Zip\7z.exe"

# Mã SHA-256: flutter = releases_windows.json chính thức; engine, usbmmidd, printer = flutter-build.yml;
# rustup-init = tệp .sha256 của static.rust-lang.org; LLVM 15.0.6 = GitHub không công bố mã, ghim mã tính ở lần tải đầu.
$LLVM_SHA = '22e2f2c38be4c44db7a1e9da5e67de2a453c5b4be9cf91e139592a63877ac0a2'
$DS = @(
    @{ tep = 'LLVM-15.0.6-win64.exe'; url = 'https://github.com/llvm/llvm-project/releases/download/llvmorg-15.0.6/LLVM-15.0.6-win64.exe'; sha = $LLVM_SHA },
    @{ tep = 'flutter_windows_3.24.5-stable.zip'; url = 'https://storage.googleapis.com/flutter_infra_release/releases/stable/windows/flutter_windows_3.24.5-stable.zip'; sha = 'b8a7485acd3c6fb23a76b7ac09f89e8d93d62fbff7147c6f5f8c5686d949eeac' },
    @{ tep = 'windows-x64-release.zip'; url = 'https://github.com/rustdesk/engine/releases/download/main/windows-x64-release.zip'; sha = 'ec8cabf36ee4ff24c8d98de25b00e70781eb03876265aee84d0fe554a110036e' },
    @{ tep = 'usbmmidd_v2.zip'; url = 'https://github.com/rustdesk-org/rdev/releases/download/usbmmidd_v2/usbmmidd_v2.zip'; sha = '629b51e9944762bae73948171c65d09a79595cf4c771a82ebc003fbba5b24f51' },
    @{ tep = 'rustdesk_printer_driver_v4-1.4.zip'; url = 'https://github.com/rustdesk/hbb_common/releases/download/driver/rustdesk_printer_driver_v4-1.4.zip'; sha = 'c4cf4d3b48c4d9079b243edc43bb1db03b076282bc259c9f49883e9db20fa8b5' },
    @{ tep = 'printer_driver_adapter.zip'; url = 'https://github.com/rustdesk/hbb_common/releases/download/driver/printer_driver_adapter.zip'; sha = 'e90e5d52c8807b4c6293c78a52479338715e0bf396b1b34802777b8c452e6781' },
    @{ tep = 'rustup-init.exe.sha256'; url = 'https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe.sha256'; sha = $null },
    @{ tep = 'rustup-init.exe'; url = 'https://static.rust-lang.org/rustup/dist/x86_64-pc-windows-msvc/rustup-init.exe'; sha = $null }
)

# 1. Tải song song (ghi .part rồi đổi tên để lần sau không dùng tệp tải dở)
$dang = @()
foreach ($d in $DS) {
    $dich = "$TAI\$($d.tep)"
    if (Test-Path $dich) { continue }
    $arg = "-fsSL --retry 5 --retry-delay 5 --connect-timeout 30 --max-time 3600 -C - -o `"$dich.part`" `"$($d.url)`""
    $p = Start-Process curl.exe -ArgumentList $arg -PassThru -NoNewWindow
    $null = $p.Handle
    $dang += @{ p = $p; d = $d; dich = $dich }
}
if (-not (Test-Path "$CC\vcpkg\.git")) {
    $p = Start-Process git.exe -ArgumentList "clone --quiet https://github.com/microsoft/vcpkg `"$CC\vcpkg`"" -PassThru -NoNewWindow
    $null = $p.Handle
    $dang += @{ p = $p; d = @{ tep = 'vcpkg (git clone)' }; dich = $null }
}
$han = (Get-Date).AddMinutes(65)
while ($dang | Where-Object { -not $_.p.HasExited }) {
    if ((Get-Date) -gt $han) { $dang | Where-Object { -not $_.p.HasExited } | ForEach-Object { taskkill.exe /T /F /PID $_.p.Id | Out-Null }; throw 'Tải quá hạn 65 phút' }
    Start-Sleep -Seconds 30
    $mb = (Get-ChildItem $TAI -File | Measure-Object Length -Sum).Sum / 1MB
    $con = @($dang | Where-Object { -not $_.p.HasExited } | ForEach-Object { $_.d.tep }) -join ', '
    Write-Host ("[{0:HH:mm:ss}] đang tải: {1:N0} MB; còn: {2}" -f (Get-Date), $mb, $con)
}
foreach ($x in $dang) {
    if ($x.p.ExitCode -ne 0) { throw "Tải lỗi $($x.d.tep), exit $($x.p.ExitCode)" }
    if ($x.dich) { Move-Item "$($x.dich).part" $x.dich -Force }
}

# 2. Kiểm mã
foreach ($d in $DS | Where-Object { $_.sha }) { Kiem-Sha256 "$TAI\$($d.tep)" $d.sha }
Kiem-Sha256 "$TAI\rustup-init.exe" ((Get-Content "$TAI\rustup-init.exe.sha256" -Raw).Trim().Split(' ')[0])
Write-Host 'Mã SHA-256 khớp hết.'

# 3. LLVM: giải nén bộ cài bằng 7z, không chạy bộ cài
if (-not (Test-Path "$CC\llvm\.xong")) {
    Chay 'cai-llvm' "`"$7Z`" x -y -bd -o`"$CC\llvm`" `"$TAI\LLVM-15.0.6-win64.exe`"" 30
    if (-not (Test-Path "$CC\llvm\bin\libclang.dll")) { throw 'LLVM: thiếu bin\libclang.dll' }
    Set-Content "$CC\llvm\.xong" 'ok'
}

# 4. Flutter SDK
if (-not (Test-Path "$CC\flutter\.xong")) {
    Chay 'cai-flutter' "`"$env:SystemRoot\System32\tar.exe`" -xf `"$TAI\flutter_windows_3.24.5-stable.zip`" -C `"$CC`"" 30
    Set-Content "$CC\flutter\.xong" 'ok'
}

# 5. Rust 1.75 riêng (RUSTUP_HOME/CARGO_HOME trong cong-cu)
if (-not (Test-Path "$CC\rustup\.xong")) {
    Chay 'cai-rust' "`"$TAI\rustup-init.exe`" -y --no-modify-path --default-host x86_64-pc-windows-msvc --default-toolchain $RUST_VER --profile minimal -c rustfmt" 30
    Set-Content "$CC\rustup\.xong" 'ok'
}

# 6. vcpkg đúng commit
if (-not (Test-Path "$CC\vcpkg\vcpkg.exe") -or (git -C "$CC\vcpkg" rev-parse HEAD) -ne $VCPKG_SHA) {
    Chay 'cai-vcpkg' "git checkout --quiet $VCPKG_SHA && call .\bootstrap-vcpkg.bat -disableMetrics" 15 "$CC\vcpkg"
}

# 7. Python venv cho build.py và generate.py
if (-not (Test-Path "$CC\venv\.xong")) {
    Chay 'cai-venv' "`"$PYTHON`" -m venv `"$CC\venv`" && copy /y `"$CC\venv\Scripts\python.exe`" `"$CC\venv\Scripts\python3.exe`" && `"$CC\venv\Scripts\python.exe`" -m pip install --only-binary=:all: brotli" 15
    Set-Content "$CC\venv\.xong" 'ok'
}

# 8. Flutter: precache + thay engine riêng của RustDesk (flutter-build.yml, bước "Replace engine")
if (-not (Test-Path "$CC\flutter\.engine-xong")) {
    Chay 'cai-flutter-precache' 'call flutter config --no-analytics --enable-windows-desktop && call flutter precache --windows' 40
    $tam = "$TAI\engine-giai-nen"
    New-Item -ItemType Directory -Force $tam | Out-Null
    Chay 'cai-engine' "`"$env:SystemRoot\System32\tar.exe`" -xf `"$TAI\windows-x64-release.zip`" -C `"$tam`"" 15
    Copy-Item "$tam\*" "$CC\flutter\bin\cache\artifacts\engine\windows-x64-release" -Recurse -Force
    Remove-Item $tam -Recurse -Force
    Set-Content "$CC\flutter\.engine-xong" 'ok'
}

Chay 'kiem-cong-cu' "rustc -V && cargo -V && clang --version && call flutter --version && vcpkg\vcpkg.exe version && python3 -c `"import brotli; print('brotli ok')`"" 10
Get-Content "$LOGDIR\kiem-cong-cu.log"
Write-Host 'CÀI CÔNG CỤ XONG'
