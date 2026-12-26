# Build bản Windows x64 (Flutter) từ một thư mục nguồn kiểu RustDesk 1.5.5. Chạy sau cai-cong-cu.ps1.
# Các bước theo .github/workflows/flutter-build.yml, job build-for-windows-flutter (dòng 185-633) và build.py.
#   powershell -NoProfile -ExecutionPolicy Bypass -File build-win.ps1 -Nguon <thư mục nguồn> -Ra <thư mục ra> [-Bien <tệp biến> | -CongKhai]
# Script này công khai được: máy chủ và khoá chỉ đọc từ tệp -Bien, không ghi ở đây, không in ra log.
param(
    [Parameter(Mandatory)][string]$Nguon,
    [Parameter(Mandatory)][string]$Ra,
    [string]$Lam,                                   # thư mục build; mặc định = Nguon nếu đã nằm trong D:\vd-build\win
    [string]$Bridge,                                # mặc định <gốc>\bridge-goc; tệp flutter_rust_bridge sinh sẵn, có tệp XONG
    [int]$HanBridgePhut = 90,
    [string]$Bien,                                  # tệp TÊN=giá trị chứa VIETDESK_MAY_CHU, VIETDESK_KHOA
    [switch]$CongKhai,                              # cho phép build không có máy chủ/khoá mặc định
    [ValidateSet('tatca', 'chuanbi')][string]$Buoc = 'tatca'   # chuanbi: dừng trước khi cần bridge
)
. "$PSScriptRoot\moi-truong.ps1"
if (-not $Bridge) { $Bridge = "$GOC\bridge-goc" }

$Nguon = (Resolve-Path $Nguon).Path.TrimEnd('\')
$Ra = [IO.Path]::GetFullPath($Ra).TrimEnd('\')
if (-not $Lam) { $Lam = if ($Nguon -like "$GOC\win\*") { $Nguon } else { "$GOC\win\app" } }
$Lam = [IO.Path]::GetFullPath($Lam).TrimEnd('\')
if ($Lam -notlike "$GOC\win\*") { throw "-Lam phải nằm trong $GOC\win" }
if ($Ra -notlike "$GOC\*") { throw "-Ra phải nằm trong $GOC" }
if (-not (Test-Path "$CC\flutter\.engine-xong")) { throw 'Chưa cài công cụ: chạy cai-cong-cu.ps1 trước' }
if (-not (Test-Path "$Nguon\libs\hbb_common\Cargo.toml")) { throw "Thiếu $Nguon\libs\hbb_common" }

# CMake/Ninja đi kèm Visual Studio Build Tools (cho crate cmake)
$vs = & "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath
$cm = "$vs\Common7\IDE\CommonExtensions\Microsoft\CMake"
$env:PATH = "$env:PATH;$cm\CMake\bin;$cm\Ninja"

# 1. Đồng bộ nguồn vào thư mục build (đường ngắn, không dấu cách); giữ cache build giữa các lần
if ($Nguon -ne $Lam) {
    if ((Test-Path $Lam) -and (Get-ChildItem $Lam -Force | Select-Object -First 1) -and -not (Test-Path "$Lam\.vd-lam")) {
        throw "$Lam không trống và không do script này tạo, không ghi đè"
    }
    New-Item -ItemType Directory -Force $Lam | Out-Null
    Set-Content "$Lam\.vd-lam" $Nguon
    $boThuMuc = foreach ($goc1 in $Nguon, $Lam) {
        foreach ($d in '.git', 'target', 'resources', 'dongoi', 'flutter\build', 'flutter\.dart_tool',
                       'flutter\windows\flutter\ephemeral', 'flutter\linux\flutter\ephemeral') { "$goc1\$d" }
    }
    $boTep = '.vd-lam', '.vd-tep', 'data.bin', 'app_metadata.toml', 'Runner.res', '.flutter-plugins', '.flutter-plugins-dependencies',
             'bridge_generated.rs', 'bridge_generated.io.rs', 'generated_bridge.dart', 'generated_bridge.freezed.dart', 'bridge_generated.h'
    # Không dùng /MIR: build.rs sinh tệp ngay trong cây nguồn (src\version.rs), xoá đi thì cargo không sinh lại.
    # Chỉ xoá tệp mà lần đồng bộ trước đã chép sang nhưng nay nguồn không còn.
    robocopy.exe $Nguon $Lam /E /R:1 /W:1 /NFL /NDL /NJH /NP /XD $boThuMuc /XF $boTep | Out-Host
    if ($LASTEXITCODE -ge 8) { throw "robocopy lỗi $LASTEXITCODE" }
    $moi = @(Get-ChildItem $Nguon -Recurse -File -Force | ForEach-Object { $_.FullName.Substring($Nguon.Length + 1) } |
        Where-Object { $_ -notmatch '^(\.git|target|resources|dongoi|flutter\\(build|\.dart_tool|(windows|linux)\\flutter\\ephemeral))\\' -and (Split-Path $_ -Leaf) -notin $boTep })
    if (Test-Path "$Lam\.vd-tep") {
        $con = [Collections.Generic.HashSet[string]]::new([string[]]$moi, [StringComparer]::OrdinalIgnoreCase)
        foreach ($t in Get-Content "$Lam\.vd-tep" -Encoding UTF8) {
            if (-not $con.Contains($t) -and (Test-Path -LiteralPath "$Lam\$t")) { Remove-Item -LiteralPath "$Lam\$t" -Force; Write-Host "  bỏ tệp đã xoá khỏi nguồn: $t" }
        }
    }
    Set-Content "$Lam\.vd-tep" $moi -Encoding UTF8
}
# build.rs chỉ sinh src\version.rs khi nó được chạy lại
if ((Test-Path "$Lam\target") -and -not (Test-Path "$Lam\src\version.rs")) { (Get-Item "$Lam\build.rs").LastWriteTime = Get-Date }

# Tên lấy từ chính nguồn, không gắn cứng
$ver    = ((Select-String -Path "$Lam\Cargo.toml" -Pattern '^version\s*=\s*"([^"]+)"' | Select-Object -First 1).Matches[0].Groups[1].Value)
$tenExe = (Select-String -Path "$Lam\flutter\windows\CMakeLists.txt" -Pattern 'set\(BINARY_NAME\s+"([^"]+)"\)').Matches[0].Groups[1].Value + '.exe'
$tenPack = (Select-String -Path "$Lam\libs\portable\Cargo.toml" -Pattern '^name\s*=\s*"([^"]+)"' | Select-Object -First 1).Matches[0].Groups[1].Value
Write-Host "Nguồn $Nguon -> build $Lam : $tenExe phiên bản $ver"

# Biến build: nguồn đọc option_env!("VIETDESK_...") thì phải có giá trị, trừ khi -CongKhai.
Get-ChildItem Env:VIETDESK_* | ForEach-Object { Remove-Item "Env:$($_.Name)" }
$canBien = @(Get-ChildItem "$Lam\src", "$Lam\libs" -Recurse -Filter *.rs |
    Select-String -Pattern 'option_env!\("(VIETDESK_\w+)"\)' -AllMatches |
    ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
$giaTri = @{}
if ($Bien) {
    foreach ($d in Get-Content $Bien -Encoding UTF8) {
        if ($d -match '^\s*(?:export\s+)?(VIETDESK_\w+)\s*=\s*(.*?)\s*$') { $giaTri[$Matches[1]] = $Matches[2].Trim('"', "'") }
    }
}
$thieu = @($canBien | Where-Object { -not $giaTri[$_] })
if ($thieu.Count -and -not $CongKhai) { throw "Thiếu biến build: $($thieu -join ', '). Truyền -Bien <tệp> hoặc -CongKhai." }
foreach ($k in $giaTri.Keys) { [Environment]::SetEnvironmentVariable($k, $giaTri[$k], 'Process') }
Write-Host "Biến build nguồn cần: $($canBien -join ', '); đã đặt: $($giaTri.Keys -join ', ')"

# 2. Patch Flutter SDK (bước "Patch flutter"); đã áp thì bỏ qua
$patch = "$Lam\.github\patches\flutter_3.24.4_dropdown_menu_enableFilter.diff"
if (-not (Test-Path $patch)) { throw "Thiếu $patch" }
Chay 'patch-flutter' "git apply --reverse --check `"$patch`" 2>nul && (echo da ap) || git apply `"$patch`"" 5 "$CC\flutter"

# 3. flutter pub get. Máy không bật Developer Mode nên không tạo được symlink plugin:
#    lần đầu pub get ghi .flutter-plugins-dependencies, ta tạo junction rồi chạy lại.
function Tao-Junction {
    $dep = "$Lam\flutter\.flutter-plugins-dependencies"
    if (-not (Test-Path $dep)) { return }
    $plugins = (Get-Content $dep -Raw | ConvertFrom-Json).plugins
    foreach ($os in 'windows', 'linux') {
        if (-not (Test-Path "$Lam\flutter\$os")) { continue }
        $thu = "$Lam\flutter\$os\flutter\ephemeral\.plugin_symlinks"
        New-Item -ItemType Directory -Force $thu | Out-Null
        foreach ($pl in $plugins.$os) {
            $lk = "$thu\$($pl.name)"
            if (-not (Test-Path $lk)) { New-Item -ItemType Junction -Path $lk -Target $pl.path.TrimEnd('\', '/') | Out-Null }
        }
    }
}
Tao-Junction
for ($i = 1; $i -le 3; $i++) {
    Chay "pub-get-$i" 'call flutter pub get --enforce-lockfile' 30 "$Lam\flutter" -ChoPhepLoi
    if ($script:MaThoat -eq 0) { break }
    if ($i -eq 3) { Get-Content "$LOGDIR\pub-get-$i.log" -Tail 30; throw 'flutter pub get thất bại' }
    Tao-Junction
}

# 4. vcpkg (bước "Install vcpkg dependencies"), đọc vcpkg.json của nguồn
Chay 'vcpkg' "`"%VCPKG_ROOT%\vcpkg.exe`" install --triplet $TRIPLET --x-install-root=`"%VCPKG_ROOT%\installed`"" 240 $Lam

# 5. Tải crate trước
Chay 'cargo-fetch' 'cargo fetch --locked --target x86_64-pc-windows-msvc' 45 $Lam
if ($Buoc -eq 'chuanbi') {
    Chay 'virtual-display' 'cargo build --locked --release' 45 "$Lam\libs\virtual_display\dylib"
    Write-Host 'CHUẨN BỊ XONG'
    return
}

# 6. Chờ tệp bridge (có hạn chót)
$hanB = (Get-Date).AddMinutes($HanBridgePhut)
while (-not (Test-Path "$Bridge\XONG")) {
    if ((Get-Date) -gt $hanB) { throw "Quá $HanBridgePhut phút vẫn chưa có $Bridge\XONG" }
    Write-Host ("[{0:HH:mm:ss}] chờ bridge ở {1} (hạn {2:HH:mm})" -f (Get-Date), $Bridge, $hanB)
    Start-Sleep -Seconds 60
}
if (Test-Path "$Bridge\SHA256SUMS") {
    foreach ($d in Get-Content "$Bridge\SHA256SUMS" | Where-Object { $_.Trim() }) {
        $ma, $tep = $d -split '\s+\*?', 2
        Kiem-Sha256 (Join-Path $Bridge $tep) $ma
    }
}
Get-ChildItem $Bridge -Recurse -File | Where-Object { $_.Name -notin 'XONG', 'SHA256SUMS' } | ForEach-Object {
    $dich = Join-Path $Lam $_.FullName.Substring($Bridge.Length + 1)
    New-Item -ItemType Directory -Force (Split-Path $dich) | Out-Null
    if (-not (Test-Path $dich) -or (Get-FileHash $dich).Hash -ne (Get-FileHash $_.FullName).Hash) { Copy-Item $_.FullName $dich -Force; Write-Host "  bridge: $dich" }
}

# 7. Build (bước "Build rustdesk")
Chay 'build-py' 'python3 .\build.py --portable --flutter --skip-portable-pack --hwcodec --vram' 240 $Lam

# 8. Gom sản phẩm vào thư mục tạm của script (xoá và dựng lại mỗi lần)
$release = "$Lam\flutter\build\windows\x64\runner\Release"
if (-not (Test-Path "$release\$tenExe")) { throw "Không thấy $release\$tenExe" }
$gom = "$Lam\dongoi"
if (Test-Path $gom) { Remove-Item $gom -Recurse -Force }
New-Item -ItemType Directory -Force $gom, "$gom\app" | Out-Null
Copy-Item "$release\*" "$gom\app" -Recurse -Force

foreach ($z in 'usbmmidd_v2.zip', 'rustdesk_printer_driver_v4-1.4.zip', 'printer_driver_adapter.zip') {
    Expand-Archive "$TAI\$z" -DestinationPath $gom -Force
}
Remove-Item "$gom\usbmmidd_v2\Win32" -Recurse -Force
Remove-Item "$gom\usbmmidd_v2\deviceinstaller64.exe", "$gom\usbmmidd_v2\deviceinstaller.exe", "$gom\usbmmidd_v2\usbmmidd.bat" -Force
Move-Item "$gom\usbmmidd_v2" "$gom\app"
New-Item -ItemType Directory -Force "$gom\app\drivers" | Out-Null
Move-Item "$gom\rustdesk_printer_driver_v4-1.4" "$gom\app\drivers\RustDeskPrinterDriver"
Move-Item "$gom\printer_driver_adapter.dll" "$gom\app" -Force
# WindowInjection.dll (RustDeskTempTopMostWindow) build từ repo khác: bỏ.
# Giấy phép đi kèm bản phát hành (AGPL-3.0)
foreach ($f in 'LICENCE', 'NOTICE.md') {
    if (Test-Path "$Lam\$f") { Copy-Item "$Lam\$f" "$gom\app" -Force }
    elseif ($canBien.Count) { throw "Nguồn thiếu $f" }
}

# 9. Gói portable (bước "Build self-extracted executable")
$res = Get-ChildItem "$Lam\flutter\build" -Recurse -Filter Runner.res | Select-Object -First 1
if ($res) { Copy-Item $res.FullName "$Lam\libs\portable\Runner.res" -Force }
$mf = "$Lam\res\manifest.xml"
$dong = [IO.File]::ReadAllLines($mf)
if ($dong -match 'dpiAware') { [IO.File]::WriteAllLines($mf, [string[]]($dong | Where-Object { $_ -notmatch 'dpiAware' })) }
Chay 'portable' "python3 .\generate.py -f `"$gom\app`" -o . -e `"$gom\app\$tenExe`"" 60 "$Lam\libs\portable"

# 10. Xuất ra
$portable = "$Lam\target\release\$tenPack.exe"
if (-not (Test-Path $portable)) { throw "Không thấy $portable" }
New-Item -ItemType Directory -Force $Ra | Out-Null
if (Test-Path "$Ra\Release") { Remove-Item "$Ra\Release" -Recurse -Force }
Copy-Item "$gom\app" "$Ra\Release" -Recurse
$tenRa = "$($tenExe -replace '\.exe$', '')-$ver-x86_64.exe"
Copy-Item $portable "$Ra\$tenRa" -Force
Remove-Item $gom -Recurse -Force

# 11. Kiểm sản phẩm
$latin = [Text.Encoding]::GetEncoding(28591)
function Doc-Nhi-Phan([string]$tep) { $latin.GetString([IO.File]::ReadAllBytes($tep)) }
function Co-Chuoi([string]$dong, [string]$can) { $dong.IndexOf($can, [StringComparison]::Ordinal) -ge 0 }
$loi = @()

# 11a. Máy chủ và khoá trong librustdesk.dll (không in giá trị)
if ($canBien.Count) {
    $dll = Doc-Nhi-Phan "$Ra\Release\librustdesk.dll"
    foreach ($k in $canBien) {
        if ($giaTri[$k]) {
            $co = Co-Chuoi $dll $latin.GetString([Text.Encoding]::UTF8.GetBytes($giaTri[$k]))
            Write-Host "librustdesk.dll chứa $k : $co"
            if (-not $co) { $loi += "librustdesk.dll không chứa $k" }
        }
    }
    foreach ($cam in 'rs-ny.rustdesk.com', 'OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=') {
        $co = Co-Chuoi $dll $cam
        Write-Host "librustdesk.dll chứa '$cam' : $co"
        if ($co) { $loi += "librustdesk.dll còn $cam" }
    }
}

# 11b. Thông tin phiên bản theo Runner.rc và biểu tượng đúng tệp .ico của nguồn
$rc = Get-Content "$Lam\flutter\windows\runner\Runner.rc" -Raw
$mongTen = @{}
foreach ($t in 'ProductName', 'OriginalFilename') { $mongTen[$t] = [regex]::Match($rc, "VALUE `"$t`", `"([^`"]*)`"").Groups[1].Value }
foreach ($cap in @(@("$Ra\Release\$tenExe", "$Lam\flutter\windows\runner\resources\app_icon.ico"), @("$Ra\$tenRa", "$Lam\res\icon.ico"))) {
    $exe, $ico = $cap
    $vi = (Get-Item $exe).VersionInfo
    foreach ($t in $mongTen.Keys) {
        $co = "$($vi.$t)".Trim()
        Write-Host "$(Split-Path $exe -Leaf) $t = '$co'"
        if ($co -cne $mongTen[$t]) { $loi += "$exe : $t = '$co', mong '$($mongTen[$t])'" }
    }
    $b = [IO.File]::ReadAllBytes($ico)
    $noiDung = Doc-Nhi-Phan $exe
    $n = [BitConverter]::ToUInt16($b, 4)
    $khop = 0
    for ($i = 0; $i -lt $n; $i++) {
        $co_ = [BitConverter]::ToInt32($b, 6 + 16 * $i + 8)
        $vt  = [BitConverter]::ToInt32($b, 6 + 16 * $i + 12)
        if (Co-Chuoi $noiDung $latin.GetString($b, $vt, $co_)) { $khop++ }
    }
    Write-Host "$(Split-Path $exe -Leaf): $khop/$n ảnh của $(Split-Path $ico -Leaf) có trong tệp"
    if ($khop -ne $n) { $loi += "$exe : biểu tượng không khớp $ico" }
}

# 11c. --version
$out = "$LOGDIR\version.out"
$p = Start-Process "$Ra\Release\$tenExe" -ArgumentList '--version' -RedirectStandardOutput $out -RedirectStandardError "$LOGDIR\version.err" -PassThru -WindowStyle Hidden
$null = $p.Handle
if (-not $p.WaitForExit(60000)) { $p.Kill(); throw '--version quá 60 giây' }
$in = "$(Get-Content $out -Raw)".Trim()
Write-Host "$tenExe --version -> '$in' (exit $($p.ExitCode))"
if ($p.ExitCode -ne 0 -or $in -cne $ver) { $loi += "--version không in $ver" }
if ($loi.Count) { $loi | ForEach-Object { Write-Host "HỎNG: $_" }; throw "Kiểm sản phẩm hỏng $($loi.Count) mục" }
foreach ($f in "$Ra\$tenRa", "$Ra\Release\$tenExe", "$Ra\Release\librustdesk.dll") {
    $i = Get-Item $f
    Write-Host ("{0}  {1} byte  sha256 {2}" -f $i.FullName, $i.Length, (Get-FileHash $f).Hash.Substring(0, 16).ToLower())
}
Write-Host 'BUILD XONG'
