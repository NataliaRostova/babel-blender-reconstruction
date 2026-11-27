<#
Render the current saved Blender project, then encode a 30 fps MP4.
Each run uses a new timestamped frame directory, so old frames are never reused.
This script does not rebuild or overwrite the Blender project.

Examples:
  .\Render-V3.2.ps1
  .\Render-V3.2.ps1 -BlenderPath 'C:\Apps\Blender\blender.exe' -FFmpegPath 'C:\Apps\ffmpeg.exe' -PythonPath 'python'
  .\Render-V3.2.ps1 -CheckOnly
#>
[CmdletBinding()]
param(
    [string]$BlenderPath = 'D:\steam\steamapps\common\Blender\blender.exe',
    [string]$FFmpegPath = '',
    [string]$PythonPath = 'python',
    [ValidateRange(1, 100)][int]$Scale = 100,
    [ValidateRange(1, 4096)][int]$Samples = 64,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'

function Resolve-RenderExecutable([string]$Candidate, [string]$Label) {
    if ([string]::IsNullOrWhiteSpace($Candidate)) {
        throw "$Label executable was not specified."
    }
    if (Test-Path -LiteralPath $Candidate -PathType Leaf) {
        return (Resolve-Path -LiteralPath $Candidate).ProviderPath
    }
    $ResolvedCommand = Get-Command -Name $Candidate -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $ResolvedCommand) {
        throw "$Label executable not found: $Candidate"
    }
    return $ResolvedCommand.Source
}

if ([string]::IsNullOrWhiteSpace($FFmpegPath)) {
    $FFmpegPath = if ($env:FFMPEG_PATH) { $env:FFMPEG_PATH } else { 'D:\app\ffmpeg\ffmpeg-2026-05-21-git-0857141823-essentials_build\bin\ffmpeg.exe' }
}
$RenderBlender = Resolve-RenderExecutable $BlenderPath 'Blender'
$RenderFFmpeg = Resolve-RenderExecutable $FFmpegPath 'FFmpeg'
$RenderPython = Resolve-RenderExecutable $PythonPath 'Python'
$ProjectFile = Join-Path $PSScriptRoot 'BABEL_Reconstruction_v3_2.blend'
$RenderScript = Join-Path $PSScriptRoot 'scripts/render_sequence.py'
$EncodeScript = Join-Path $PSScriptRoot 'scripts/encode_video.py'
$AudioFile = Join-Path $PSScriptRoot 'assets/audio/reference_mix.m4a'
foreach ($RequiredFile in @($ProjectFile, $RenderScript, $EncodeScript, $AudioFile)) {
    if (-not (Test-Path -LiteralPath $RequiredFile -PathType Leaf)) {
        throw "Required project file missing: $RequiredFile"
    }
}

if ($CheckOnly) {
    Write-Output "Ready: Blender=$RenderBlender"
    Write-Output "Ready: FFmpeg=$RenderFFmpeg"
    Write-Output "Ready: Python=$RenderPython"
    Write-Output "Ready: Project=$ProjectFile"
    return
}

$FrameFolderName = 'v32-render-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
$FrameDirectory = Join-Path (Join-Path $PSScriptRoot 'renders') $FrameFolderName
$OutputName = 'BABEL-' + $FrameFolderName + '.mp4'
if (Test-Path -LiteralPath $FrameDirectory) {
    throw "The new render directory already exists. Run again to use a fresh timestamp: $FrameDirectory"
}
New-Item -ItemType Directory -Path $FrameDirectory | Out-Null
New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot 'deliverables') -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot 'qa') -Force | Out-Null

Write-Output "Rendering the saved project into $FrameDirectory"
& $RenderBlender --background $ProjectFile --python-exit-code 1 --python $RenderScript -- --scale $Scale --samples $Samples --folder $FrameFolderName
if ($LASTEXITCODE -ne 0) {
    throw "Blender rendering failed (exit $LASTEXITCODE). Completed PNGs remain in $FrameDirectory."
}

Write-Output 'Encoding 595 frames at 30 fps with the reference audio mix.'
& $RenderPython $EncodeScript --folder $FrameFolderName --output $OutputName --ffmpeg $RenderFFmpeg
if ($LASTEXITCODE -ne 0) {
    throw "Video encoding failed (exit $LASTEXITCODE). Rendered PNGs remain in $FrameDirectory."
}
$OutputFile = Join-Path (Join-Path $PSScriptRoot 'deliverables') $OutputName
if (-not (Test-Path -LiteralPath $OutputFile -PathType Leaf)) {
    throw "Encoding returned without the expected output: $OutputFile"
}
Write-Output "Completed: $OutputFile"
