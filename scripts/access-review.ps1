<#
.SYNOPSIS
    Lists who can reach CivicLoop in Azure, and flags what should not be there.
.DESCRIPTION
    Run once a month and keep the CSV. Needs the Az PowerShell module and a signed-in session.
.EXAMPLE
    ./scripts/access-review.ps1 -ResourceGroup civicloop -Approved you@torontomu.ca
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $ResourceGroup,
    [Parameter(Mandatory)] [string[]] $Approved,
    [string] $OutFile = "access-review_$(Get-Date -Format yyyy-MM-dd).csv"
)
$ErrorActionPreference = 'Stop'

$people = Get-AzRoleAssignment -ResourceGroupName $ResourceGroup | ForEach-Object {
    $name = if ($_.SignInName) { $_.SignInName } else { $_.DisplayName }
    $finding = if ($_.ObjectType -eq 'Unknown') { 'Account was deleted: remove' }
               elseif ($_.ObjectType -eq 'User' -and $name -notin $Approved) { 'Not approved: remove or approve' }
               elseif ($_.RoleDefinitionName -eq 'Owner' -and $_.ObjectType -ne 'User') { 'An application is an owner: reduce' }
               else { '' }
    [pscustomobject]@{ Kind = 'Role'; Name = $name; Access = $_.RoleDefinitionName; Where = $_.Scope; Finding = $finding }
}

$ports = Get-AzNetworkSecurityGroup -ResourceGroupName $ResourceGroup | ForEach-Object {
    foreach ($rule in $_.SecurityRules | Where-Object { $_.Direction -eq 'Inbound' -and $_.Access -eq 'Allow' }) {
        $open = ($rule.SourceAddressPrefix | Where-Object { $_ -in '*', 'Internet', '0.0.0.0/0' }).Count -gt 0
        $extra = @($rule.DestinationPortRange | Where-Object { $_ -notin '80', '443' })
        $finding = if ($open -and $extra.Count) { "Open to everyone on port $($extra -join ', '): close" } else { '' }
        [pscustomobject]@{ Kind = 'Port'; Name = $rule.Name; Access = $rule.DestinationPortRange -join ','; Where = $rule.SourceAddressPrefix -join ','; Finding = $finding }
    }
}

$all = @($people) + @($ports)
$all | Export-Csv -Path $OutFile -NoTypeInformation:($PSVersionTable.PSVersion.Major -lt 6)
$all | Format-Table -AutoSize
$found = @($all | Where-Object Finding)
Write-Output "$($all.Count) entries, $($found.Count) to act on. Saved to $OutFile"
if ($found.Count) { exit 1 }
