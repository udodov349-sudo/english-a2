<#
  Хук перед выполнением команды в оболочке (OpenHands: pre_tool_use, matcher terminal).

  Два режима:
    из OpenHands — JSON на stdin: {"tool_name":"terminal","tool_input":{"command":"..."}}
    вручную      — powershell -File .openhands/hooks/validate-bash.ps1 -Command "<строка>"

  Код выхода: 0 — можно, 2 — запрещено. OpenHands блокирует только код 2,
  единица здесь означала бы «запрет, который ничего не запрещает».

  Имена переменных латиницей, файл с BOM: PowerShell 5.1 читает .ps1 без BOM
  как ANSI и ломает кириллицу.
#>
param(
    [string]$Command = ''
)

$raw = ''
if (-not $Command -and [Console]::IsInputRedirected) {
    # OpenHands пишет JSON в UTF-8; читаем байты именно как UTF-8,
    # иначе кириллица в путях и командах превращается в мусор.
    $reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
    $raw = $reader.ReadToEnd()
}
if (-not $Command -and $raw) {
    try { $event = $raw | ConvertFrom-Json } catch { $event = $null }
    if ($event -and $event.tool_input -and $event.tool_input.command) {
        $Command = [string]$event.tool_input.command
    }
}

$Command = ($Command -as [string]).Trim()
if (-not $Command) {
    Write-Output 'Хук: команда не передана — пропуск.'
    exit 0
}

function Deny([string]$reason) {
    [Console]::Error.WriteLine("ЗАПРЕЩЕНО: $reason")
    [Console]::Error.WriteLine("Команда: $Command")
    exit 2
}

$rules = @(
    @{ pattern = 'git\s+push.*(--force|-f)(\s|$).*\b(master|main)\b'; reason = 'Перезапись основной ветки силой — только по «да» владельца' },
    @{ pattern = 'git\s+push.*--delete'; reason = 'Удаление ветки в удалённом репозитории — только по «да» владельца' },
    @{ pattern = 'git\s+reset\s+--hard';      reason = 'Сброс с потерей работы — только по «да» владельца' },
    @{ pattern = 'Remove-Item.*-Recurse';     reason = 'Массовое удаление — только через карантин' },
    @{ pattern = '\brm\s+-rf\b';              reason = 'Массовое удаление — только через карантин' },
    @{ pattern = '\bformat(\.com)?\s+[a-z]:';  reason = 'Форматирование диска запрещено' },
    @{ pattern = 'Set-ExecutionPolicy';       reason = 'Смена политики выполнения — уровнем выше проекта' },
    @{ pattern = 'npm\s+install\s+-g';        reason = 'Глобальная установка пакетов запрещена' },
    @{ pattern = 'npm\s+config\s+set';        reason = 'Правка конфигурации пакетного менеджера запрещена' },
    @{ pattern = 'pip\s+(install|uninstall)(?!.*--user)'; reason = 'Установка пакетов вне проекта — только с --user или по согласованию' },
    @{ pattern = 'Invoke-WebRequest.*\|';     reason = 'Скачивание с выполнением на лету запрещено' }
)

foreach ($rule in $rules) {
    if ($Command -match $rule.pattern) { Deny $rule.reason }
}

$secrets = @('sk-[A-Za-z0-9]{20,}', 'pza_[A-Za-z0-9]{20,}', 'ghp_[A-Za-z0-9]{20,}')
foreach ($pattern in $secrets) {
    if ($Command -match $pattern) {
        Deny 'в команде похоже на ключ. Ключи берутся из окружения, не пишутся в команду.'
    }
}

Write-Output 'Хук: команда разрешена.'
exit 0
