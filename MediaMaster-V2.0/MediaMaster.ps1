<#  MediaMaster.ps1
    --------------------------------
.SYNOPSIS
    Semi-automatic PowerShell controller for running the Python media pipeline (Merge, Split, Encode).

.DESCRIPTION
    MediaMaster.ps1 orchestrates the workflow by invoking the underlying Python scripts:
        MergeMedia.py --> SplitMedia.py --> EncodeMedia.py

.PARAMETER StartFolder
    The working directory for all operations. Default is current directory.

.PARAMETER Mode
    One or more pipeline stages: Merge, Split, Encode. Default: all three.

.PARAMETER SegmentLength
    Segment duration in seconds for splitting (default: 3000).

.PARAMETER TimestampFile
    Optional text file containing timestamps for splitting.

.PARAMETER Type
    Video filter preset for EncodeMedia.py ("anime", "ai-anime", "hybrid", "live"). Default: ai-anime.

.PARAMETER MaxParallel
    Maximum number of parallel encoding jobs (default: 2).

.PARAMETER DebugMode
    Enable verbose debugging output.

.EXAMPLE
    Run full pipeline:
        .\MediaMaster.ps1 -StartFolder "D:\Workspace"

.EXAMPLE
    Run only merge + encode:
        .\MediaMaster.ps1 -Mode Merge,Encode

.EXAMPLE
    Run encode with custom filter:
        .\MediaMaster.ps1 -Mode Encode -Type hybrid

.NOTES
    - StartFolder is passed to all modules.
    - Designed for semi-automatic workflows.    
    - Next version: Each module should run independently. Currently, only SplitMedia and VerifyMedia did it. 
    - Next version: Filter_Chain should able to detect the video type.
    - Next version: parameter switch need unitfy. (e.g. --STARTFOLDER = (--startfolder, -startfolder, -Startfolder ...))
    
#>

param(
    [Alias("s")]
    [string]$StartFolder = ".",
    [string[]]$Mode = @("Merge","Split","Encode", "Verify"),
    [int]$SegmentLength = 3300,
    [string]$TimestampFile = "",
    [string]$Type = "ai-anime",
    [int]$MaxParallel = 2,
    [switch]$DebugMode
)

# --- Normalize and validate StartFolder ---
try {
    $StartFolder = (Resolve-Path $StartFolder).ProviderPath
}
catch {
    Write-Host "ERROR: StartFolder is invalid: $StartFolder"
    exit 1
}

if (-not (Test-Path $StartFolder)) {
    Write-Host "ERROR: StartFolder does not exist: $StartFolder"
    exit 1
}

Write-Host "Working directory: $StartFolder"
Write-Host ""

function Test-File {
    param([string]$Path)
    return (Test-Path $Path -PathType Leaf)
}

$modes = $Mode | ForEach-Object { $_.Substring(0,1).ToUpper() + $_.Substring(1).ToLower() }

# ============================================================
# === Stage 1: Merge =========================================
# ============================================================
if ($modes -contains "Merge") {
    Write-Host "=== Stage 1: Merge ==="
    Write-Host "Running MergeMedia.py..."
    
    $mergeScript = Join-Path $PSScriptRoot "MergeMedia.py"
    if (Test-File $mergeScript) {
        $cmdArgs = @("$mergeScript", "--StartFolder", "$StartFolder")
        if ($DebugMode) { $cmdArgs += "--DebugMode" }
        & python @cmdArgs
    } else {
        Write-Host "WARNING: MergeMedia.py not found. Skipping."
    }
    Write-Host ""
}

# ============================================================
# === Stage 2: Split =========================================
# ============================================================
if ($modes -contains "Split") {
    Write-Host "=== Stage 2: Split ==="

    $hasMerged = (Get-ChildItem -Path $StartFolder -File | Where-Object { 
        $_.Name -match "^merged_.*\.(mp4|mkv|webm|mov|m4v|avi|flv)$" 
    }).Count -gt 0

    if (-not $hasMerged) {
        Write-Host "SKIP Split: No 'merged_*' files found."
    }
    else {
        Write-Host "Running SplitMedia.py..."
        $splitScript = Join-Path $PSScriptRoot "SplitMedia.py"
        if (Test-File $splitScript) {
            # $cmdArgs = @("$splitScript", "--StartFolder", "$StartFolder", "--SegmentLength", "$SegmentLength")
            # if ($TimestampFile) { $cmdArgs += @("--TimestampFile", "$TimestampFile") }

            $cmdArgs = @("$splitScript", "--StartFolder", "$StartFolder")
            if ($TimestampFile) { 
                $cmdArgs += @("--TimestampFile", "$TimestampFile") 
            } else {
                $cmdArgs += @("--SegmentLength", "$SegmentLength")
            }
            if ($DebugMode) { $cmdArgs += "--DebugMode" }
            & python @cmdArgs
        } else {
            Write-Host "WARNING: SplitMedia.py not found. Skipping."
        }
    }
    Write-Host ""
}

# ============================================================
# === Stage 3: Encode ========================================
# ============================================================
if ($modes -contains "Encode") {
    Write-Host "=== Stage 3: Encode ==="

    $hasSplits = (Get-ChildItem -Path $StartFolder -File | Where-Object { 
        $_.Name -match "^split_.*\.(mp4|mkv|webm|mov|m4v|avi|flv)$" 
    }).Count -gt 0

    if (-not $hasSplits) {
        Write-Host "SKIP Encode: No 'split_*' files found to encode."
    }
    else {
        Write-Host "Running EncodeMedia.py..."
        $encodeScript = Join-Path $PSScriptRoot "EncodeMedia.py"
        if (Test-File $encodeScript) {
            $cmdArgs = @("$encodeScript", 
                        "--StartFolder", "$StartFolder",
                        "--Type", "$Type", 
                        "--MaxParallel", "$MaxParallel")
            if ($DebugMode) { $cmdArgs += "--DebugMode" }
            & python @cmdArgs
        } else {
            Write-Host "WARNING: EncodeMedia.py not found. Skipping."
        }
    }
    Write-Host ""
}

# ============================================================
# === Stage 4: Verify ========================================
# ============================================================
if ($modes -contains "Verify") {
    Write-Host "=== Stage 4: Verify ==="

    $hasEncoded = (Get-ChildItem -Path $StartFolder -File | Where-Object { 
        $_.Name -match "^encoded_.*\.(mp4|mkv|webm|mov|m4v|avi|flv)$" 
    }).Count -gt 0

    if (-not $hasEncoded) {
        Write-Host "SKIP Verify: No 'encoded_*' files found to verify."
    }
    else {
        Write-Host "Running VerifyMediaBatch.py..."
        $verifyScript = Join-Path $PSScriptRoot "VerifyMediaBatch.py"
        if (Test-File $verifyScript) {
            $cmdArgs = @("$verifyScript", "--StartFolder", "$StartFolder")
            & python @cmdArgs
        } else {
            Write-Host "WARNING: VerifyMediaBatch.py not found. Skipping."
        }
    }
    Write-Host ""
}

Write-Host "=== MediaMaster Completed ==="