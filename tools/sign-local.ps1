# Re-sign the built exe with the local self-signed code signing certificate.
# Run this after every PyInstaller rebuild.
$cert = Get-ChildItem Cert:/CurrentUser/My -CodeSigningCert |
    Sort-Object NotAfter -Descending | Select-Object -First 1
if (-not $cert) { Write-Error "No code signing certificate in Cert:/CurrentUser/My"; exit 1 }

Get-ChildItem (Join-Path $PSScriptRoot "..\dist\*.exe") | ForEach-Object {
    try {
        $result = Set-AuthenticodeSignature -FilePath $_.FullName -Certificate $cert `
            -HashAlgorithm SHA256 -TimestampServer "http://timestamp.digicert.com" -ErrorAction Stop
    } catch {
        $result = Set-AuthenticodeSignature -FilePath $_.FullName -Certificate $cert -HashAlgorithm SHA256
    }
    Write-Output ("{0} -> {1}" -f $_.Name, $result.Status)
}
