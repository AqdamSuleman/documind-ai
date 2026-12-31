"""Fetch the pinned, public MiniLM files once. Inference never uses the network."""

import hashlib
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_DIR = Path(__file__).resolve().parents[1] / ".models" / "all-MiniLM-L6-v2"
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
}


def verified(path: Path, checksum: str) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest() == checksum


def download_model() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=MODEL_DIR) as temp:
        for name, checksum in FILES.items():
            target = MODEL_DIR / Path(name).name
            if verified(target, checksum):
                continue
            print(f"Downloading {name}...", flush=True)
            url = f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{name}"
            pending = Path(temp) / target.name
            with urlopen(url, timeout=180) as source, pending.open("wb") as output:
                copyfileobj(source, output)
            if not verified(pending, checksum):
                raise SystemExit(f"Checksum mismatch for {name}. Please retry.")
            pending.replace(target)
    print(f"Verified local files for {MODEL_ID}.")


if __name__ == "__main__":
    try:
        download_model()
    except OSError as exc:
        raise SystemExit(
            f"Model download failed ({type(exc).__name__}). Please retry."
        ) from None
