Set-StrictMode -Version Latest

# Ensure Python dependencies are available (idempotent)
uv sync

$jenaVersion = "5.6.0" # Check the latest version at https://jena.apache.org/download/index.cgi#apache-jena-binary-distributions

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

function Get-JenaHome {
    $jenaHome = Get-ChildItem -Path $scriptRoot -Filter "apache-jena-*" -Recurse -Directory |
        Select-Object -First 1

    if (-not $jenaHome) {
        return $null
    }

    return $jenaHome.FullName
}

function Invoke-DownloadFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Uri,

        [Parameter(Mandatory = $true)]
        [string]$OutFile
    )

    try {
        Invoke-WebRequest -Uri $Uri -OutFile $OutFile -ErrorAction Stop | Out-Null
    }
    catch {
        # Remove any partial file written to disk
        Remove-Item $OutFile -Force -ErrorAction SilentlyContinue
        throw
    }

    if (-not (Test-Path $OutFile)) {
        throw "Download completed but output file was not created: $OutFile"
    }

    $downloaded = Get-Item $OutFile -ErrorAction Stop
    if ($downloaded.Length -le 0) {
        Remove-Item $OutFile -Force -ErrorAction SilentlyContinue
        throw "Downloaded file is empty: $OutFile"
    }
}

function Install-JenaIfMissing {
    $existingJenaHome = Get-JenaHome
    if ($existingJenaHome) {
        return $existingJenaHome
    }

    $zipFile = Join-Path $scriptRoot "apache-jena-$jenaVersion.zip"
    $primaryUrl = "https://downloads.apache.org/jena/binaries/apache-jena-$jenaVersion.zip"
    $fallbackUrl = "https://archive.apache.org/dist/jena/binaries/apache-jena-$jenaVersion.zip"

    if (-not (Test-Path $zipFile)) {
        # Don't use Write-Output here, otherwise status strings get captured
        # into $JENA_HOME when the function result is assigned to a variable.
        Write-Host "Downloading Apache Jena from $primaryUrl..."
        try {
            Invoke-DownloadFile -Uri $primaryUrl -OutFile $zipFile
        }
        catch {
            Write-Warning "Download from primary URL failed: $($_.Exception.Message)"
            Write-Host "Retrying download from $fallbackUrl..."
            try {
                Invoke-DownloadFile -Uri $fallbackUrl -OutFile $zipFile
            }
            catch {
                Write-Error "Failed to download Apache Jena from both URLs. Check your network/proxy settings and try again."
                Write-Error "Primary:  $primaryUrl"
                Write-Error "Fallback: $fallbackUrl"
                Write-Error "Last error: $($_.Exception.Message)"
                Exit 1
            }
        }
    }

    Write-Host "Expanding $zipFile into $scriptRoot..."
    try {
        Expand-Archive -Path $zipFile -DestinationPath $scriptRoot -Force -ErrorAction Stop
    }
    catch {
        Write-Error "Failed to expand ZIP: $zipFile"
        Write-Error "Error: $($_.Exception.Message)"
        Write-Error "Try deleting the ZIP and re-running this script."
        Exit 1
    }

    Remove-Item $zipFile -ErrorAction SilentlyContinue

    $jenaHome = Get-JenaHome
    if (-not $jenaHome) {
        Write-Error "Apache Jena home directory not found after installation attempt."
        Exit 1
    }

    return $jenaHome
}

$JENA_HOME = Install-JenaIfMissing

# Add the Jena BAT directory to PATH if not already present
$jenaBatPath = Join-Path $JENA_HOME "bat"
if (-not ($env:PATH -split ';' -contains $jenaBatPath)) {
    $env:PATH += ";$jenaBatPath"
}

# Set the JENA_HOME environment variable unconditionally
$env:JENA_HOME = $JENA_HOME

Write-Host "Apache Jena initialized. You can execute all BAT commands in '$jenaBatPath'."