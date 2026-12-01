param([string]$Output = 'data/market/filing_coverage_2026-11-22_v1')
# Historical blanket-pending worksheet builder, superseded by sampling QA.
# Preserve existing outputs; use the policy-aware Python preparation route.
if (Test-Path -LiteralPath (Join-Path $PSScriptRoot '../configs/corpus_qa.sampling_v1.json')) {
    throw 'Superseded review policy: run python -m secstab.corpus_qa, then python -m secstab.dataset_prepare. See docs/CORPUS_QA_POLICY.md.'
}
# Offline coverage only. Never computes targets, predictions or outcome comparisons.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
function Read-Json($Path) { $value = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json; return $value }
function Hash($Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
$checks = [System.Collections.Generic.List[object]]::new()
function Verify($Path, $Expected) {
    if ((Hash $Path) -ne $Expected) { throw "Hash mismatch: $Path" }
    $checks.Add([ordered]@{path=$Path; sha256=$Expected})
}
if (Test-Path -LiteralPath $Output) { throw 'Preserve previous output; choose a new version' }
$absolute = [IO.Path]::GetFullPath((Join-Path (Get-Location) $Output))
$allowed = [IO.Path]::GetFullPath((Join-Path (Get-Location) 'data/market')) + [IO.Path]::DirectorySeparatorChar
if (-not $absolute.StartsWith($allowed, [StringComparison]::OrdinalIgnoreCase)) { throw 'Output must be under ignored data/market' }
$validation = 'data/market/wrds_validation_2026-11-19_v2'
$session = 'data/market/wrds_2026-11-19_v2'
$hashes = Read-Json "$validation/output_hashes.json"
foreach ($p in $hashes.PSObject.Properties) { Verify (Join-Path $validation $p.Name) $p.Value }
$contract = Read-Json "$validation/return_contract.json"
foreach ($p in $contract.evidence_files.PSObject.Properties) { Verify $p.Name $p.Value }
Verify "$session/manifest.json" $contract.retrieval_manifest_sha256
$receipt = Read-Json "$validation/retrieval_manifest_snapshot.json"
$complete = @($receipt.queries | Where-Object status -eq 'complete')
foreach ($q in $complete) {
    Verify "$session/$($q.name).csv" $q.sha256
    Verify "$session/$($q.name).sql" $q.sql_sha256
}
$inventory = @(Read-Json 'data/history/inventory_v1/filings_inventory.json')
$headers = @(Read-Json 'data/history/headers_v1/headers_inventory.json')
$v3 = Read-Json 'data/history/corpus_v3/manifest.json'
Verify 'data/history/corpus_v2/manifest.json' $v3.v2_manifest_sha256
Verify 'data/history/corpus_v3/candidate_catalog.json' $v3.catalog_sha256
Verify 'data/history/jnj_exhibits_v1/manifest.json' $v3.exhibit_manifest_sha256
$catalog = @(Read-Json 'data/history/corpus_v3/candidate_catalog.json')
$v2 = Read-Json 'data/history/corpus_v2/manifest.json'
$v1 = Read-Json 'data/history/corpus_v1/manifest.json'
$mappings = @(Read-Json "$validation/reviewed_mapping.json")
$panel = @(Import-Csv "$validation/panel/resolved_panel.csv")
$market = @(Import-Csv "$session/130_080_market.csv")
$dates = @($market.dlycaldt | Sort-Object -Unique)
if ($dates.Count -ne $market.Count -or $dates[-1] -ne '2026-09-30') { throw 'Unexpected source calendar' }
if ($panel.Count -ne 35255 -or @($panel.ticker|Sort-Object -Unique).Count -ne 11) { throw 'Unexpected resolved panel size' }
if (@($panel|Where-Object ticker -eq XOM).Count) { throw 'XOM must remain excluded' }
$byTicker = @{}
foreach ($g in ($panel | Group-Object ticker)) {
    $d = @($g.Group.date | Sort-Object -Unique)
    if ($d.Count -ne $g.Count -or ($d -join ',') -ne ($dates -join ',')) { throw "Date/duplicate conflict: $($g.Name)" }
    $byTicker[$g.Name] = $d
}
$rows = [System.Collections.Generic.List[object]]::new()
foreach ($f in $inventory) {
    foreach ($e in $f.metadata_evidence) { Verify (Join-Path 'data/history/inventory_v1' $e.metadata_path) $e.metadata_sha256 }
    $h = @($headers|Where-Object document_id -eq $f.document_id)
    $c = @($catalog|Where-Object key -eq "$($f.cik)/$($f.accession)")
    if ($h.Count -ne 1 -or $c.Count -ne 1) { throw 'Nonunique filing/header/candidate' }
    $h=$h[0]; $c=$c[0]
    Verify (Join-Path 'data/history/headers_v1' $h.header_path) $h.header_sha256
    Verify $c.text_path $c.text_sha256
    if ($c.admitted -or $c.status -ne 'extracted_pending_review') { throw 'Review state changed; require new admission-aware design' }
    $ex = @($v3.exhibits|Where-Object key -eq $c.key)
    if ($ex.Count) {
        $map = $ex[0].source_map_path; $mapHash=$ex[0].source_map_sha256
        Verify $ex[0].source.path $ex[0].source.sha256
        $extraSource=$ex[0].source.source_url
    } else {
        $o=$v2.outcomes.PSObject.Properties[$c.key].Value
        $map=Join-Path 'data/history/corpus_v2' $o.source_map.path; $mapHash=$o.source_map.sha256
        $extraSource=''
    }
    Verify $map $mapHash
    # Primary bytes remain in v1 even when v2/v3 revise extraction.
    $source=$v1.sources.PSObject.Properties[$c.key].Value
    Verify (Join-Path 'data/history/corpus_v1' $source.path) $source.sha256
    $localClock=[datetime]::ParseExact($h.acceptance_clock_unzoned,'yyyyMMddHHmmss',[cultureinfo]::InvariantCulture)
    $acceptDate=$localClock.ToString('yyyy-MM-dd')
    # Conditional availability approximation, NOT approved financial eligibility.
    $after=@($dates|Where-Object { $_ -gt $acceptDate })
    $anchor=if($after.Count){$after[0]}else{''}
    $matches=@($mappings|Where-Object { $_.status -eq 'resolved' -and $_.cik -eq $f.cik })
    $resolved=$matches.Count -gt 0
    $atAnchor=@($matches|Where-Object {$_.valid_from -le $anchor -and $_.valid_to -ge $anchor})
    if($atAnchor.Count -gt 1){throw 'Overlapping dated identity mapping'}
    $trailing=0; $subsequent=0
    if($resolved -and $anchor){
        $firmDates=$byTicker[$f.ticker]
        $trailing=@($firmDates|Where-Object {$_ -le $anchor}).Count
        $subsequent=@($firmDates|Where-Object {$_ -gt $anchor}).Count
    }
    $reasons=[System.Collections.Generic.List[string]]::new()
    $reasons.Add('text_pending_human_boundary_cleanup_review')
    $reasons.Add('public_availability_not_approved')
    if(-not $resolved){$reasons.Add('XOM_successor_mapping_policy_not_approved')}
    if($ex.Count){$reasons.Add('JNJ_exhibit_scope_comparability_pending')}
    if(-not $anchor){$reasons.Add('acceptance_after_available_financial_endpoint')}
    if($resolved -and $trailing -lt 252){$reasons.Add('insufficient_252_trailing_at_candidate_anchor')}
    if($resolved -and $subsequent -lt 63){$reasons.Add('insufficient_63_subsequent_at_candidate_anchor')}
    $rows.Add([pscustomobject][ordered]@{
        ticker=$f.ticker; cik=$f.cik; accession=$f.accession; report_date=$f.report_date; filing_date=$f.filing_date
        accepted_at_api=$f.accepted_at_api; acceptance_clock_unzoned=$h.acceptance_clock_unzoned
        acceptance_timezone_interpretation='America/New_York; conditional; availability pending'
        candidate_anchor_close_date=$anchor; financial_endpoint='2026-09-30'
        mapping_status=$(if($resolved){'resolved_integration_only'}else{'excluded_unresolved_policy'})
        dated_mapping_intervals=($matches|ForEach-Object {"$($_.permno):$($_.valid_from):$($_.valid_to)"}) -join ';'
        mapping_valid_at_candidate_anchor=($atAnchor.Count -eq 1)
        mapping_evidence="$validation/reviewed_mapping.json"; extraction_status=$c.status
        financial_text_admitted=$false; human_review_status='pending'; availability_status=$h.review_status
        trailing_available=$trailing; trailing_252=[Math]::Min(252,$trailing)
        subsequent_available=$subsequent; subsequent_21=[Math]::Min(21,$subsequent); subsequent_63=[Math]::Min(63,$subsequent)
        count_scope='at conditional first-session-after-acceptance anchor; counts only, not monthly experiment rows'
        exclusion_reasons=$reasons -join ';'; source_url=$f.source_url; filing_index_url=$f.filing_index_url
        extra_source_url=$extraSource; header_url=$h.source_url; text_path=$c.text_path; text_sha256=$c.text_sha256
        source_map_path=$map; source_map_sha256=$mapHash; primary_source_sha256=$source.sha256
    })
}
if ($rows.Count -ne 143 -or @($rows|Where-Object mapping_status -eq resolved_integration_only).Count -ne 131) { throw 'Inventory join count changed' }
# Deterministic next batch: two JNJ referrals, earliest JPM recovery, then earliest/latest per resolved issuer.
$keys=[System.Collections.Generic.HashSet[string]]::new()
foreach($r in @($rows|Where-Object extra_source_url -ne '')){[void]$keys.Add($r.accession)}
[void]$keys.Add(@($rows|Where-Object ticker -eq JPM|Sort-Object filing_date)[0].accession)
foreach($g in ($rows|Where-Object mapping_status -eq resolved_integration_only|Group-Object ticker)){
    $ordered=@($g.Group|Sort-Object filing_date); [void]$keys.Add($ordered[0].accession); [void]$keys.Add($ordered[-1].accession)
}
New-Item -ItemType Directory -Path $Output | Out-Null
$rows|Export-Csv -LiteralPath "$Output/filing_coverage.csv" -NoTypeInformation -Encoding UTF8
$lines=[System.Collections.Generic.List[string]]::new()
$lines.Add('# Next human review batch - November 22, 2026')
$lines.Add('')
$lines.Add('All decisions blank. No admission. Inspect full source, map, boundaries, intervening subsections and cleanup; separately review header timezone/public availability and dated security assignment. Author/independent reviewer role must be recorded. JNJ requires an explicit exhibit comparability decision. The prior 70-entry worksheet is preserved; this is a smaller next batch, not a completed audit.')
$lines.Add('')
$lines.Add('| Filing | Source evidence | Local candidate and map | Required focus | Decision | Reviewer / role / date | Notes / availability decision |')
$lines.Add('|---|---|---|---|---|---|---|')
foreach($r in ($rows|Where-Object {$keys.Contains($_.accession)}|Sort-Object ticker,filing_date)){
    $extra=if($r.extra_source_url){" [exhibit]($($r.extra_source_url))"}else{''}
    $focus=if($r.extra_source_url){'Referral/full-exhibit scope'}elseif($r.ticker -eq 'JPM'){'Recovered boundaries / full coverage'}else{'Early/latest layout / cleanup'}
    $lines.Add("| $($r.ticker) $($r.accession) | [10-K]($($r.source_url)) [header]($($r.header_url))$extra | [text](../$($r.text_path.Replace('\','/'))) [map](../$($r.source_map_path.Replace('\','/'))) | $focus | | | |")
}
$worksheet='reports/human_review_batch_2026-11-22.md'
if(Test-Path $worksheet){throw 'Preserve existing review worksheet'}
$lines|Set-Content -LiteralPath $worksheet -Encoding UTF8
$summary=[ordered]@{inventory_filings=$rows.Count; resolved_company_filings=131; excluded_XOM_filings=12
    resolved_companies=11; resolved_financial_rows=$panel.Count; dates=$dates.Count; endpoint=$dates[-1]
    admitted_financial_text=0; pending_candidates=$rows.Count; review_batch=$keys.Count
    complete_queries_verified=$complete.Count; hash_checks=$checks.Count; outcome_comparisons=$false
    count_definition='Observed sessions at conditional first-session-after-acceptance anchor; no outcomes calculated'
    source_commit='363a6566c1f077e3fadc1d68230f8932b5f65b29'; python_checks='Blocked: existing venv base interpreter unavailable'}
$summary|ConvertTo-Json -Depth 5|Set-Content "$Output/summary.json" -Encoding UTF8
$checks|ConvertTo-Json -Depth 5|Set-Content "$Output/verified_inputs.json" -Encoding UTF8
$summary|ConvertTo-Json
