"""Query the active Windows connection profile. Never collect remote addresses."""

import json
from collections import defaultdict

from kit import shell

REPORT = r"""Add-Type -AssemblyName System.Runtime.WindowsRuntime
$connection=[Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType=WindowsRuntime]::GetInternetConnectionProfile()
if (!$connection) { throw 'No Internet profile is active.' }
$record=[Windows.Networking.Connectivity.AttributedNetworkUsage, Windows.Networking.Connectivity, ContentType=WindowsRuntime]
$states=[Windows.Networking.Connectivity.NetworkUsageStates, Windows.Networking.Connectivity, ContentType=WindowsRuntime]::new()
$any=[Windows.Networking.Connectivity.TriStates, Windows.Networking.Connectivity, ContentType=WindowsRuntime]::DoNotCare
$states.Roaming=$any
$states.Shared=$any
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
  $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
$list=[System.Collections.Generic.IReadOnlyList`1].MakeGenericType($record)
$stop=[DateTimeOffset]::Now
$result=$connection.GetAttributedNetworkUsageAsync($stop.AddDays(-[int]$env:NBS_DAYS), $stop, $states)
$task=$asTask.MakeGenericMethod($list).Invoke($null,@($result))
$data=$task.GetAwaiter().GetResult()
$rows=@(foreach($row in $data) {
  $name=$row.AttributionName
  if (!$name) { $name=[IO.Path]::GetFileName($row.AttributionId) }
  [pscustomobject]@{name=$name; down=$row.BytesReceived; up=$row.BytesSent}
})
ConvertTo-Json -Compress -InputObject $rows"""


def summarize(records):
    totals = defaultdict(lambda: [0, 0])
    for row in records:
        name = row["name"] or "Unattributed"
        totals[name][0] += int(row["down"])
        totals[name][1] += int(row["up"])
    return sorted(
        ((name, down, up, down + up) for name, (down, up) in totals.items()),
        key=lambda row: -row[-1],
    )


def usage(days):
    if days not in (1, 7, 30):
        raise ValueError("Choose 1, 7 or 30 days.")
    return summarize(json.loads(shell(REPORT, {"NBS_DAYS": str(days)})))
