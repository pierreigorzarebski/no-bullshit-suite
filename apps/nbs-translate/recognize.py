"""Use the OCR engine and languages already installed on this Windows PC."""

import os
import subprocess
import tempfile
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageOps

from raster import render

SCRIPT = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and
  $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1

function Wait-Operation($operation,[Type]$resultType) {
  $task = $asTask.MakeGenericMethod($resultType).Invoke($null,@($operation))
  return $task.GetAwaiter().GetResult()
}
$storage = [Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null = [Windows.Storage.FileAccessMode,Windows.Storage,ContentType=WindowsRuntime]
$decoder = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$ocr = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$engine = $ocr::TryCreateFromUserProfileLanguages()
if (!$engine) { throw 'Install a Windows OCR language pack for your profile.' }
$file = Wait-Operation ($storage::GetFileFromPathAsync($env:NBS_OCR_FILE)) $storage
$stream = Wait-Operation ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime])
try {
  $reader = Wait-Operation ($decoder::CreateAsync($stream)) $decoder
  $bitmap = Wait-Operation ($reader.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
  try {
    $result = Wait-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
    foreach ($line in $result.Lines) {
      $line.Text
    }
  } finally { $bitmap.Dispose() }
} finally { $stream.Dispose() }
"""


def engine(image):
    # The PowerShell source is fixed. No user-supplied path is interpreted as code.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "page.png"
        image.convert("RGBA").save(path)
        powershell = (
            Path(os.environ["SystemRoot"])
            / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        result = subprocess.run(
            [
                str(powershell),
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                SCRIPT,
            ],
            env=dict(os.environ, NBS_OCR_FILE=str(path.resolve())),
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode:
            raise OSError(result.stderr.strip()[:500] or "Could not run Windows OCR.")
        return result.stdout.strip()


def tiles(image):
    """Split tall screenshots at a quiet row near each tile boundary."""
    if image.width > 3500:
        image = image.resize(
            (3500, max(1, round(image.height * 3500 / image.width))),
            Image.Resampling.LANCZOS,
        )
    y = 0
    while y < image.height:
        stop = min(y + 3500, image.height)
        if stop < image.height:
            band = image.crop((0, stop - 320, image.width, stop)).convert("L")

            def contrast(i, band=band):
                values = band.crop((0, i, band.width, i + 1)).getextrema()
                return values[1] - values[0]

            stop -= 320 - min(range(318, 0, -1), key=contrast)
        yield image.crop((0, y, image.width, stop))
        y = stop


def pages(source):
    if isinstance(source, Image.Image):
        yield source
    elif Path(source).suffix.lower() == ".pdf":
        with pdfium.PdfDocument(str(source)) as doc:
            for index in range(len(doc)):
                yield render(doc, index, scale=2.25)
    else:
        with Image.open(source) as image:
            for i in range(getattr(image, "n_frames", 1)):
                image.seek(i)
                yield ImageOps.exif_transpose(image).convert("RGB")


def extract(source, progress, recognizer=engine):
    results = []
    for page, image in enumerate(pages(source), 1):
        parts = []
        for number, tile in enumerate(tiles(image), 1):
            progress(f"Reading page {page}   ·   Section {number}")
            parts.append(recognizer(tile))
        results.append("\n".join(parts))
    return "\n\n".join(results)
