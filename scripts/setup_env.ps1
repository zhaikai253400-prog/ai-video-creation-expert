# 跨平台环境自检与依赖安装 —— Windows PowerShell 版
# 用法:
#   powershell -ExecutionPolicy Bypass -File setup_env.ps1 -Check                       只检测，不安装（默认先跑这个）
#   powershell -ExecutionPolicy Bypass -File setup_env.ps1 -Check -Route plan           按路线检测：plan / generate / local-video / full
#   powershell -ExecutionPolicy Bypass -File setup_env.ps1 -Yes -Route local-video      检测并自动安装缺失项
# 路线判定见 skills/video-studio/references/dependency-decision.md；不带 -Route 时按 full（ffmpeg 必需）处理
# 本文件必须以 UTF-8 BOM 保存，否则 Windows PowerShell 5.1 会按 GBK 读取导致中文乱码甚至解析失败
param([switch]$Yes, [switch]$Check, [string]$Route = 'full')

try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

function Say($msg) { Write-Host $msg }
function Test-Cmd($name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function Update-SessionPath {
  # winget/choco 装完只改了注册表里的 PATH，这里刷新到当前会话，复检才能认出来
  $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
  $user = [Environment]::GetEnvironmentVariable('Path', 'User')
  $env:Path = "$machine;$user"
}
function Confirm-Install($name) {
  if ($Check) { Say "  （-Check 模式：只报告，不安装）"; return $false }
  if ($Yes) { return $true }
  $ans = Read-Host "检测到缺少 ${name}，是否现在安装？[Y/n]"
  return ([string]::IsNullOrEmpty($ans) -or $ans -ieq 'y' -or $ans -ieq 'yes')
}
function Get-Python {
  foreach ($c in @('python', 'python3', 'py')) {
    if (Test-Cmd $c) {
      try {
        if ($c -eq 'py') { & $c -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,6) else 1)" 2>$null }
        else { & $c -c "import sys; sys.exit(0 if sys.version_info >= (3,6) else 1)" 2>$null }
        if ($LASTEXITCODE -eq 0) { return $c }
      } catch {}
    }
  }
  return $null
}

$mode = if ($Check) { 'check' } elseif ($Yes) { 'yes' } else { 'ask' }
$routeLower = $Route.ToLowerInvariant()
if (@('plan','generate','local-video','full') -notcontains $routeLower) {
  Say "未知路线 '$Route'，按 full（ffmpeg 必需）处理"
  $routeLower = 'full'
}
$needFF = @('plan','generate') -notcontains $routeLower
$ffLabel = if ($needFF) { '必需' } else { '不需要' }
Say "== 系统: Windows PowerShell $($PSVersionTable.PSVersion)  模式: $mode  路线: ${routeLower}（ffmpeg: ${ffLabel}） =="

# ---------- ffmpeg / ffprobe ----------
if ((Test-Cmd 'ffmpeg') -and (Test-Cmd 'ffprobe')) {
  Say "[OK] ffmpeg 已安装: $((ffmpeg -version 2>&1 | Select-Object -First 1))"
} elseif (-not $needFF) {
  Say "[不需要] ffmpeg / ffprobe（路线 $routeLower 不依赖本地视频处理；后续要合成/抽帧请用 -Route local-video 重跑）"
} else {
  Say "[缺失] ffmpeg / ffprobe（必需：路线 $routeLower 要做本地视频处理）"
  if (Confirm-Install 'ffmpeg') {
    if (Test-Cmd 'winget') {
      Say "  使用 winget 安装 Gyan.FFmpeg ..."
      winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
    } elseif (Test-Cmd 'choco') {
      Say "  使用 Chocolatey 安装 ffmpeg ..."
      choco install ffmpeg -y
    } elseif (Test-Cmd 'scoop') {
      Say "  使用 Scoop 安装 ffmpeg ..."
      scoop install ffmpeg
    } else {
      Say "  未找到 winget/choco/scoop。"
      Say "  方案A: 安装 App Installer 后使用 winget install Gyan.FFmpeg"
      Say "  方案B: 下载 https://www.gyan.dev/ffmpeg/builds/ 的 essentials 包，解压并把 bin 加入 PATH"
    }
    Update-SessionPath
  }
}

# ---------- bash ----------
if (Test-Cmd 'bash') {
  Say "[OK] bash 已安装: $((bash --version 2>&1 | Select-Object -First 1))"
} else {
  Say "[缺失] bash（video-studio 的 .sh 脚本需要）"
  if (Confirm-Install 'Git for Windows（自带 Git Bash）') {
    if (Test-Cmd 'winget') {
      winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
    } elseif (Test-Cmd 'choco') {
      choco install git -y
    } else {
      Say "  请手动安装 Git for Windows: https://git-scm.com/download/win"
      Say "  或用管理员 PowerShell 执行: wsl --install"
    }
    Update-SessionPath
  }
  Say "  装好后用 Git Bash 或 WSL 运行 .sh 脚本，不要把 bash 语法粘到 PowerShell"
}

# ---------- Python 3 ----------
$py = Get-Python
if ($py) {
  Say "[OK] Python: $((& $py --version 2>&1))（命令名 ${py}）"
} else {
  Say "[缺失] Python 3（分镜检查、字幕检查脚本需要；应用商店占位程序不算）"
  if (Confirm-Install 'Python 3') {
    if (Test-Cmd 'winget') {
      winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
    } elseif (Test-Cmd 'choco') {
      choco install python -y
    } else {
      Say "  请从 https://www.python.org/downloads/ 安装，并勾选 Add python.exe to PATH"
    }
    Update-SessionPath
    $py = Get-Python
  }
}

# ---------- 可选：whisper / edge-tts ----------
if (Test-Cmd 'whisper') { Say "[OK] whisper（字幕转写）" } else { Say "[可选] whisper 未安装：需要自动转写时 pip install -U openai-whisper，或请用户提供字幕稿" }
if (Test-Cmd 'edge-tts') { Say "[OK] edge-tts（临时配音）" } else { Say "[可选] edge-tts 未安装：需要临时配音时 pip install edge-tts（需联网），或请用户提供配音" }

# ---------- 中文字体 ----------
Say "== 中文字体 =="
if (Test-Path 'C:\Windows\Fonts\msyh.ttc') {
  Say "[OK] fontname=Microsoft YaHei (C:/Windows/Fonts/msyh.ttc)"
} elseif (Test-Path 'C:\Windows\Fonts\simhei.ttf') {
  Say "[OK] fontname=SimHei (C:/Windows/Fonts/simhei.ttf)"
} else {
  Say "[提示] 未找到微软雅黑/黑体，Windows 通常自带，请检查系统字体目录"
}

# ---------- 复检 ----------
Say "== 复检 =="
$ff = (Test-Cmd 'ffmpeg') -and (Test-Cmd 'ffprobe')
$bs = Test-Cmd 'bash'
if (-not $ff -and -not $needFF) {
  if ($bs -and $py) {
    Say "[PASS] 路线 $routeLower 的工具链就绪（不依赖 ffmpeg）；路线升级到要合成/抽帧时须重检"
  } elseif ($bs) {
    Say "[PASS-部分] 路线 $routeLower 就绪但缺 Python 3：分镜/字幕检查脚本不可用"
  } else {
    Say "[FAIL] 仍有依赖未就绪:"
    if (-not $bs) { Say "  - bash 未就绪（分镜 lint 等 .sh 脚本需要 Git Bash / WSL）" }
    Say "如果刚装完仍提示缺失，请关闭并重开终端后再运行本脚本复检。"
    exit 1
  }
} elseif ($ff -and $bs -and $py) {
  Say "[PASS] 工具链就绪，可以开工（.sh 脚本请用 Git Bash / WSL 运行）"
} elseif ($ff -and $bs) {
  Say "[PASS-部分] ffmpeg 与 bash 就绪，可以剪辑合成；缺 Python 3 时分镜/字幕检查脚本不可用"
} else {
  Say "[FAIL] 仍有依赖未就绪:"
  if (-not $ff) { Say "  - ffmpeg / ffprobe 未就绪（路线 $routeLower 必需）" }
  if (-not $bs) { Say "  - bash 未就绪" }
  Say "如果刚装完仍提示缺失，请关闭并重开终端后再运行本脚本复检。"
  exit 1
}
