<#
.SYNOPSIS
    Tải 50 tài liệu Markdown mẫu từ GitLab Handbook công khai vào data/raw/gitlab_handbook.
.DESCRIPTION
    Script dùng cho bước chuẩn bị dữ liệu RAG + phân quyền (RBAC) của dự án corp-ops-agent.
    Chạy độc lập bằng PowerShell có sẵn trên Windows, không cần cài thêm thư viện ngoài.
#>

$ErrorActionPreference = "Stop"

$ProjectId = "gitlab-com%2Fcontent-sites%2Fhandbook"
$ApiBase = "https://gitlab.com/api/v4/projects/$ProjectId/repository"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$TargetDir = Join-Path $RepoRoot "data\raw\gitlab_handbook"
$TargetCount = 50

$Sections = @(
    @{ Path = "content/handbook/people-group"; Category = "people_hr"; Roles = @("employee", "hr"); Quota = 13 },
    @{ Path = "content/handbook/it"; Category = "it_ops"; Roles = @("employee", "it_admin"); Quota = 6 },
    @{ Path = "content/handbook/finance"; Category = "finance"; Roles = @("hr"); Quota = 12 },
    @{ Path = "content/handbook/company"; Category = "company"; Roles = @("employee"); Quota = 12 },
    @{ Path = "content/handbook/total-rewards"; Category = "hr_rewards"; Roles = @("hr"); Quota = 6 },
    @{ Path = "content/handbook/legal"; Category = "legal"; Roles = @("employee", "hr"); Quota = 6 }
)

New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
$Manifest = @()
$Seen = @{}

foreach ($sec in $Sections) {
    if ($Manifest.Count -ge $TargetCount) { break }

    $encodedPath = [System.Uri]::EscapeDataString($sec.Path)
    $treeUrl = "$ApiBase/tree?path=$encodedPath&recursive=true&per_page=100&ref=main"
    Write-Host "Scanning $($sec.Path) ..."

    try {
        $items = Invoke-RestMethod -Uri $treeUrl -Headers @{ "User-Agent" = "corp-ops-agent-fetcher/1.0" } -TimeoutSec 20
    } catch {
        Write-Host "  Skipped $($sec.Path): $_"
        continue
    }

    $added = 0
    foreach ($item in $items) {
        if ($Manifest.Count -ge $TargetCount -or $added -ge $sec.Quota) { break }
        if ($item.type -ne "blob" -or -not $item.path.EndsWith(".md")) { continue }
        if ($Seen.ContainsKey($item.path)) { continue }

        $encodedFile = [System.Uri]::EscapeDataString($item.path)
        $rawUrl = "$ApiBase/files/$encodedFile/raw?ref=main"
        try {
            $resp = Invoke-WebRequest -Uri $rawUrl -Headers @{ "User-Agent" = "corp-ops-agent-fetcher/1.0" } -TimeoutSec 20 -UseBasicParsing
            $content = $resp.Content
        } catch {
            continue
        }

        if ($null -eq $content -or $content.Trim().Length -lt 400) { continue }

        $Seen[$item.path] = $true
        $relName = $item.path.Replace("content/handbook/", "").Replace("/", "__")
        $catDir = Join-Path $TargetDir $sec.Category
        New-Item -ItemType Directory -Force -Path $catDir | Out-Null
        $outFile = Join-Path $catDir $relName
        [System.IO.File]::WriteAllText($outFile, $content, [System.Text.Encoding]::UTF8)

        $added++
        $idx = $Manifest.Count + 1
        $relLocalPath = "data/raw/gitlab_handbook/$($sec.Category)/$relName"
        $Manifest += [PSCustomObject]@{
            index = $idx
            local_path = $relLocalPath
            repo_path = $item.path
            source_url = "https://gitlab.com/gitlab-com/content-sites/handbook/-/blob/main/$($item.path)"
            category = $sec.Category
            suggested_acl_roles = $sec.Roles
            size_chars = $content.Length
        }
        Write-Host ("  [{0:D2}/{1}] Saved {2} ({3} chars)" -f $idx, $TargetCount, $relName, $content.Length)
    }
}

$manifestPath = Join-Path $TargetDir "manifest.json"
$Manifest | ConvertTo-Json -Depth 4 | Set-Content -Path $manifestPath -Encoding UTF8
Write-Host "`nDone! Saved $($Manifest.Count) files to $TargetDir"
Write-Host "Manifest: $manifestPath"
