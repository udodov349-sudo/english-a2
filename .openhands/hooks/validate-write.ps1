<#
  Хук перед записью файла (OpenHands: pre_tool_use, matcher file_editor).

  Два режима:
    из OpenHands — JSON на stdin: {"tool_name":"file_editor","tool_input":{"command":"str_replace","path":"...","file_text":"..."}}
    вручную      — powershell -File .openhands/hooks/validate-write.ps1 -Path "<путь>" -Text "<содержимое>"

  Код выхода: 0 — можно, 2 — запрещено. OpenHands блокирует только код 2.

  Имена переменных латиницей, файл с BOM: PowerShell 5.1 читает .ps1 без BOM
  как ANSI и ломает кириллицу.
#>
param(
    [string]$Path = '',
    [string]$Text = ''
)

$raw = ''
if (-not $Path -and [Console]::IsInputRedirected) {
    # OpenHands пишет JSON в UTF-8; читаем байты именно как UTF-8,
    # иначе кириллица в путях превращается в мусор и запрет не сработает.
    $reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
    $raw = $reader.ReadToEnd()
}
if ($raw) {
    try { $event = $raw | ConvertFrom-Json } catch { $event = $null }
    if ($event -and $event.tool_input) {
        $toolInput = $event.tool_input
        if (-not $Path -and $toolInput.path) { $Path = [string]$toolInput.path }
        if (-not $Text) {
            $parts = @($toolInput.file_text, $toolInput.new_str, $toolInput.old_str) | Where-Object { $_ }
            $Text = ($parts -join "`n")
        }
    }
}

if (-not $Path) {
    Write-Output 'Хук: путь не передан — пропуск.'
    exit 0
}

function Deny([string]$reason) {
    [Console]::Error.WriteLine("ЗАПРЕЩЕНО: $reason")
    [Console]::Error.WriteLine("Файл: $Path")
    exit 2
}

$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$full = if ([System.IO.Path]::IsPathRooted($Path)) { $Path } else { Join-Path $root $Path }
$relative = $full.Replace($root, '').TrimStart('\', '/').Replace('\', '/')
$relative = $relative -replace '^(\./)+', ''

if ($relative -match '^материалы/') {
    Deny 'папка материалы/ — присланное владельцем, только чтение.'
}

if ($relative -match '(ключ|secret|_секрет)' -and $Text -match 'sk-[A-Za-z0-9]{20,}') {
    Deny 'похоже на реальный ключ в файле с «ключ/secret» в имени.'
}

if ($Text -match '(?i)(anthropic|claude)' -and $relative -match '^(src|content|сборка)/') {
    Deny 'в коде продукта не должно быть следов чужого ИИ-сервиса — используется свой API.'
}

if ($relative -match '^src/' -and $Text -match 'console\.log\(') {
    Deny 'console.log в src/ — сборка его вырежет, писать не нужно.'
}

Write-Output "Хук: запись в $relative разрешена."
exit 0
