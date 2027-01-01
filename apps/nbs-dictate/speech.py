"""The optional, shared CPU recognizer. Never send media to the download hosts."""

import json
import os
import shutil
import subprocess
import tempfile
import wave as pcm
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

from desktop import BASE
from engine import HIDDEN, digest

CLI_URL = "https://github.com/ggml-org/whisper.cpp/releases/download/b5907/whisper-bin-x64.zip"
CLI_SHA = "ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b"
MODEL_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin"
MODEL_SHA = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"
CACHE = BASE / "engines" / "whisper-b5907-base"
MODEL = "ggml-base.bin"
FILES = {
    "ggml-base.dll": "8d39c07aa87336605b9f635a620dca54717a05ee469a0a8360a98548c13f79f0",
    "ggml-cpu-alderlake.dll": "ad8f82b0844638d32ae3430164253c2959c6ced3df91dfe537bf4a4659a78192",
    "ggml-cpu-cannonlake.dll": "ee77279108cabd969f343d59e1b276cd4865e253fd9a95ff2964a3ffc8deb1e1",
    "ggml-cpu-cascadelake.dll": "5fc36128c3fd4bdd9695a15a6fb107f0ddae8dfdfff5ebeb2c164cb86fab6c44",
    "ggml-cpu-haswell.dll": "4f73242546d21ac9d969d7f0b65b59425b6735f200a282217e4bcdb1241b7412",
    "ggml-cpu-icelake.dll": "0c81fb0c1eb667d16704db6769746452204765948e0acccf5a4ac0c24d48de87",
    "ggml-cpu-sandybridge.dll": "7359322839c10611644a5f4905ae2bf94727f0d75199f7952c0156bbc07428a4",
    "ggml-cpu-skylakex.dll": "1677c24c9dfc47e78af1a23151c39d7275198bc6195c6d3c6b303ab845527d48",
    "ggml-cpu-sse42.dll": "12750ca1f363f89aac65897eec07e263f529fd4935d0ee12922663c7904b95e2",
    "ggml-cpu-x64.dll": "c693e520294a5c4c664676d32a5adbd4dd4afc737abd7f722299833d46807ad1",
    "ggml.dll": "854b3c776bf7b5dfe12dc64206a81fece241582d49adff87346b934e1f006361",
    "whisper-cli.exe": "5d6dfed3346283b7deda6059540903c9fcffb438bdb9691dbbef8703215e74ab",
    "whisper.dll": "9b97c86cc0980bf630c673916b2ab7a3f8f591bc8ed59361210d21d111b61e79",
}
LANGUAGES = {
    "Auto detect": "auto",
    "English": "en",
    "French": "fr",
    "Spanish": "es",
    "German": "de",
    "Italian": "it",
    "Portuguese": "pt",
    "Dutch": "nl",
    "Polish": "pl",
    "Russian": "ru",
    "Ukrainian": "uk",
    "Arabic": "ar",
    "Hindi": "hi",
    "Chinese": "zh",
    "Japanese": "ja",
    "Korean": "ko",
    "Swedish": "sv",
    "Turkish": "tr",
    "Vietnamese": "vi",
    "Indonesian": "id",
}


@dataclass(frozen=True)
class Recognizer:
    cli: Path
    model: Path


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    text: str

    def __post_init__(self):
        if not 0 <= self.start < self.end or not self.text.strip():
            raise ValueError("A subtitle needs text and a positive time range.")


def override():
    cli = os.getenv("NBS_WHISPER")
    model = os.getenv("NBS_WHISPER_MODEL")
    if not cli and not model:
        return None
    for value, extension in ((cli, ".exe"), (model, ".bin")):
        path = Path(value or "")
        if (
            not path.is_absolute()
            or path.suffix.casefold() != extension
            or not path.is_file()
        ):
            raise ValueError(
                "Set both NBS_WHISPER and NBS_WHISPER_MODEL to absolute paths to a trusted CLI and model."
            )
    return Recognizer(Path(cli), Path(model))


def cached(folder=CACHE):
    return all((folder / name).is_file() for name in (*FILES, MODEL))


def verify(folder):
    # The CPU dispatcher loads a DLL selected at runtime. Verify every variant.
    allowed = {**FILES, MODEL: MODEL_SHA}
    if {p.name for p in folder.iterdir()} != set(allowed):
        raise ValueError(
            f"Unexpected speech cache contents. Move this folder and retry: {folder}"
        )
    for name, pin in allowed.items():
        path = folder / name
        if path.is_symlink() or not path.is_file() or digest(path) != pin:
            raise ValueError(
                f"Speech file failed verification. Move this folder and retry: {folder}"
            )
    return Recognizer(folder / "whisper-cli.exe", folder / MODEL)


def download(job, url, path, size, pin, caption):
    with urlopen(url, timeout=45) as source, path.open("xb") as target:
        if not source.geturl().startswith("https://"):
            raise OSError("Unverified download location.")
        progress = -1
        while block := source.read(256 * 1024):
            job.check()
            if target.tell() + len(block) > size:
                raise ValueError("Speech download exceeds expected size.")
            target.write(block)
            percent = target.tell() * 100 // size
            if percent // 5 != progress:
                progress = percent // 5
                job.report(f"{caption}   ·   {percent}%")
    if path.stat().st_size != size or digest(path) != pin:
        raise ValueError("Speech download failed verification.")


def prepare(job, allow_download, folder=CACHE):
    if custom := override():
        return custom
    job.report("Checking speech files…")
    if folder.exists():
        return verify(folder)
    if not allow_download:
        raise ValueError("Speech files are missing. Run setup again.")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as temp:
        archive = Path(temp) / "engine.zip"
        ready = Path(temp) / "ready"
        ready.mkdir()
        download(job, CLI_URL, archive, 9168428, CLI_SHA, "Downloading whisper.cpp")
        with zipfile.ZipFile(archive) as source:
            for name in FILES:
                with (
                    source.open("Release/" + name) as member,
                    (ready / name).open("xb") as out,
                ):
                    shutil.copyfileobj(member, out)
        download(
            job,
            MODEL_URL,
            ready / MODEL,
            147951465,
            MODEL_SHA,
            "Downloading multilingual model",
        )
        verify(ready)
        job.check()
        try:
            ready.rename(folder)
        except FileExistsError:
            pass  # The other speech tool may have finished first.
    return verify(folder)


def parse(data):
    cues = []
    for part in data["transcription"]:
        text = " ".join(part["text"].split())
        start, end = part["offsets"]["from"], part["offsets"]["to"]
        if text and end > start:
            cues.append(Cue(start, end, text))
    if not cues:
        raise ValueError("No speech detected. Check the recording and language.")
    return cues


def has_signal(job, path):
    # A model may hallucinate words on entirely silent input.
    with pcm.open(str(path), "rb") as audio:
        while frames := audio.readframes(16000):
            job.check()
            if frames.strip(b"\x00"):
                return True
    return False


def recognize(job, engine, path, language):
    # Only the local decoder receives the user's original path.
    with tempfile.TemporaryDirectory(prefix="nbs-speech-") as temp:
        wave = Path(temp) / "audio.wav"
        out = Path(temp) / "captions"
        job.report("Preparing 16 kHz audio…")
        job.run(
            [
                *job.source(path),
                "-map",
                "0:a:0",
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                "-map_metadata",
                "-1",
                wave,
            ]
        )
        if not has_signal(job, wave):
            raise ValueError("This recording is silent.")
        if engine.cli.parent == CACHE:
            verify(CACHE)
        job.check()
        job.report("Recognizing speech locally…")
        command = [
            engine.cli,
            "-ng",
            "-m",
            engine.model,
            "-l",
            language,
            "-oj",
            "-of",
            out,
            "-ml",
            "44",
            "-sow",
            "-f",
            wave,
        ]
        with subprocess.Popen(
            command,
            cwd=engine.cli.parent,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=HIDDEN,
        ) as child:
            while True:
                try:
                    _, log = child.communicate(timeout=0.15)
                    break
                except subprocess.TimeoutExpired:
                    if job.cancel.is_set():
                        child.kill()
                        child.communicate()
                        job.check()
        job.check()
        result = out.with_suffix(".json")
        if child.returncode or not result.is_file():
            detail = log.decode("utf-8", "replace").strip()[-320:]
            raise ValueError("Speech recognition failed. " + detail)
        return parse(json.loads(result.read_text(encoding="utf-8")))
