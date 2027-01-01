"""Read the CTranslate2 / SentencePiece subset of Argos language packs."""

import hashlib
import json
import re
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import ctranslate2
import sentencepiece

OFFERS = {
    "English → French": (
        "en_fr",
        "3a65ed83364f4e7b06e30f9dd823db1934899ed3ce839e63f46dc7b09dc797b4",
    ),
    "French → English": (
        "fr_en",
        "3b3052fee6bb1e8e8e632a26a723eb2a2c7710dfe73ba61ffd9b83e85d4f14c1",
    ),
}
LIMIT = 512 * 1024**2
FILES = (
    "sentencepiece.model",
    "model/config.json",
    "model/model.bin",
    "model/shared_vocabulary.json",
    "model/source_vocabulary.json",
    "model/target_vocabulary.json",
)


def fetch(name, folder):
    pair, expected = OFFERS[name]
    request = urllib.request.Request(
        f"https://argos-net.com/v1/translate-{pair}-1_9.argosmodel",
        headers={"User-Agent": "NBS-Translate/0.1"},
    )
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "pack"
        with (
            urllib.request.urlopen(request, timeout=40) as response,
            path.open("wb") as target,
        ):
            while chunk := response.read(256 * 1024):
                if target.tell() + len(chunk) > LIMIT:
                    raise ValueError("Unexpectedly large pack.")
                target.write(chunk)
        return install(path, folder, expected)


def install(path, folder, expected=None):
    if path.stat().st_size > LIMIT:
        raise ValueError("Language packs must be smaller than 512 MiB.")
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if expected and digest != expected:
        raise ValueError("Pack checksum changed. Installation cancelled.")
    destination = folder / digest
    if destination.exists():
        return destination
    folder.mkdir(parents=True, exist_ok=True)
    with (
        zipfile.ZipFile(path) as archive,
        tempfile.TemporaryDirectory(dir=folder) as temp,
    ):
        items = archive.infolist()
        meta = [i for i in items if i.filename.endswith("/metadata.json")]
        if (
            len(meta) != 1
            or meta[0].file_size > 65536
            or sum(i.file_size for i in items) > LIMIT
        ):
            raise ValueError("Unsupported or oversized pack.")
        prefix = meta[0].filename.removesuffix("metadata.json")
        data = json.loads(archive.read(meta[0]))
        names = [data.get(k) for k in ("from_name", "to_name")]
        if not all(
            isinstance(n, str) and 0 < len(n) < 60 and n.isprintable() for n in names
        ) or data.get("target_prefix"):
            raise ValueError(
                "Choose a single language pair with a SentencePiece tokenizer."
            )
        # Only write known data files. Stanza pickles and archive paths are ignored.
        stage = Path(temp) / "data"
        (stage / "model").mkdir(parents=True)
        for file in FILES:
            if prefix + file in archive.namelist():
                with (
                    archive.open(prefix + file) as reader,
                    (stage / file).open("wb") as writer,
                ):
                    shutil.copyfileobj(reader, writer)
        if not (stage / FILES[0]).exists() or not ctranslate2.contains_model(
            str(stage / "model")
        ):
            raise ValueError("Missing SentencePiece or CTranslate2 model.")
        (stage / "name.txt").write_text(" → ".join(names), encoding="utf-8")
        stage.rename(destination)
    return destination


def detokenize(tokens):
    # A target word can be missing from the source language's tokenizer.
    return "".join(tokens).replace("▁", " ").strip()


def translate(path, text):
    if not text.strip() or len(text) > 12000:
        raise ValueError("Enter 1 to 12,000 characters.")
    piece = sentencepiece.SentencePieceProcessor(
        model_file=str(path / "sentencepiece.model")
    )
    engine = ctranslate2.Translator(
        str(path / "model"), device="cpu", compute_type="int8", intra_threads=3
    )
    output = []
    for line in text.split("\n"):
        sentences = []
        for part in re.split(r"(?<=[.!?。！？])\s+", line.strip()):
            tokens = piece.encode(part, out_type=str)
            sentences.extend(tokens[i : i + 200] for i in range(0, len(tokens), 200))
        results = (
            engine.translate_batch(
                sentences, max_batch_size=8, beam_size=2, max_decoding_length=420
            )
            if sentences
            else []
        )
        output.append(" ".join(detokenize(r.hypotheses[0]) for r in results))
    return "\n".join(output)
