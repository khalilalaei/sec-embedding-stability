param([string]$Output='data/market/filing_coverage_2026-11-22_v1')
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
function Assert($Condition,$Message){if(-not $Condition){throw $Message}}
$rows=@(Import-Csv "$Output/filing_coverage.csv")
Assert ($rows.Count -eq 143) 'Inventory rows lost'
Assert (@($rows.accession|Sort-Object -Unique).Count -eq 143) 'Duplicate accession'
Assert (@($rows|Where-Object ticker -eq XOM).Count -eq 12) 'XOM audit rows lost'
Assert (@($rows|Where-Object financial_text_admitted -ne False).Count -eq 0) 'Pending text admitted'
$mapped=@($rows|Where-Object mapping_status -eq resolved_integration_only)
Assert ($mapped.Count -eq 131) 'Wrong resolved filing count'
Assert (@($mapped.ticker|Sort-Object -Unique).Count -eq 11) 'Wrong resolved issuers'
Assert (@($mapped|Where-Object {[int]$_.subsequent_21 -eq 21}).Count -eq 131) 'Wrong complete primary horizon count'
Assert (@($mapped|Where-Object {[int]$_.subsequent_63 -eq 63}).Count -eq 130) 'Incomplete 63-session label incorrectly completed'
$market=@(Import-Csv data/market/wrds_2026-11-19_v2/130_080_market.csv)
$dates=@($market.dlycaldt|Sort-Object -Unique)
$zone=[TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')
foreach($r in $rows){
    Assert ($r.exclusion_reasons.Contains('text_pending_human_boundary_cleanup_review')) 'Missing pending reason'
    Assert ($r.exclusion_reasons.Contains('public_availability_not_approved')) 'Availability gate lost'
    $clock=[datetime]::ParseExact($r.acceptance_clock_unzoned,'yyyyMMddHHmmss',[cultureinfo]::InvariantCulture)
    $utc=[TimeZoneInfo]::ConvertTimeToUtc($clock,$zone)
    Assert ($utc -eq ([datetimeoffset]::Parse($r.accepted_at_api)).UtcDateTime) 'ET/API clock mismatch'
    $expected=@($dates|Where-Object {$_ -gt $clock.ToString('yyyy-MM-dd')})[0]
    Assert ($r.candidate_anchor_close_date -eq $expected) 'Candidate anchor is not next source session'
    if($r.ticker -eq 'XOM'){
        Assert ($r.mapping_status -eq 'excluded_unresolved_policy' -and [int]$r.trailing_available -eq 0 -and [int]$r.subsequent_available -eq 0) 'XOM admitted/count leakage'
    }else{
        $index=[array]::IndexOf($dates,$r.candidate_anchor_close_date)
        Assert ([int]$r.trailing_available -eq $index+1) 'Trailing clock/off-by-one error'
        Assert ([int]$r.subsequent_available -eq $dates.Count-$index-1) 'Subsequent clock/off-by-one error'
        Assert ([int]$r.trailing_252 -eq [Math]::Min(252,$index+1)) 'Trailing window cap wrong'
        Assert ([int]$r.subsequent_21 -eq [Math]::Min(21,$dates.Count-$index-1)) '21 window cap wrong'
        Assert ([int]$r.subsequent_63 -eq [Math]::Min(63,$dates.Count-$index-1)) '63 window cap wrong'
        Assert ($r.mapping_valid_at_candidate_anchor -eq 'True') 'Anchor outside mapping'
    }
}
$worksheet=Get-Content -Raw reports/human_review_batch_2026-11-22.md
Assert (([regex]::Matches($worksheet,'\| \| \| \|')).Count -eq 23) 'Review decisions not blank or count wrong'
foreach($m in [regex]::Matches($worksheet,'\]\(\.\./([^\)]+)\)')){Assert (Test-Path -LiteralPath $m.Groups[1].Value) 'Broken local review link'}
$before=(Get-FileHash "$Output/filing_coverage.csv").Hash
$rejected=$false
try { & ./scripts/build_financial_coverage.ps1 -Output $Output } catch { $rejected=$_.Exception.Message -like 'Preserve previous output*' }
Assert $rejected 'Existing output not protected'
Assert ((Get-FileHash "$Output/filing_coverage.csv").Hash -eq $before) 'No-overwrite check modified artifact'
Write-Output 'PASS: 143 filing joins, ET/API clocks, next-session timing, window counts, XOM/pending gates, 23 blank reviews, links and no-overwrite protection'
