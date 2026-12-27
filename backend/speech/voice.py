"""The voice of the interviewer. Its model runs inside this service, and is downloaded once.

Run this file to download the model and to create a sample of each voice.
"""

import io
from functools import lru_cache
from pathlib import Path

import numpy as np
import soundfile
from huggingface_hub import hf_hub_download
from kokoro_onnx.chunker import split_phonemes
from kokoro_onnx.tokenizer import Tokenizer
from kokoro_onnx.trim import trim
from onnxruntime import InferenceSession

from config import settings

MODELS_FOLDER = Path(__file__).parent / "models"
# The revision is fixed, so the model never changes by itself.
MODEL = "onnx-community/Kokoro-82M-v1.0-ONNX"
REVISION = "1939ad2a8e416c0acfeecc08a694d14ef25f2231"
SAMPLE_RATE = 24_000
PAUSE = np.zeros(SAMPLE_RATE // 3, dtype=np.float32)  # Between two parts of a long text

SAMPLE_TEXT = (
    "Hello, and welcome. I had a look at your resume, and I really liked your last project. "
    "So, tell me: what was the hardest part of it, and how did you solve it?"
)
SAMPLE_VOICES = [
    *("af_heart", "af_bella", "af_nicole", "af_sarah", "af_aoede", "am_michael", "am_fenrir", "am_puck"),
    *("bf_emma", "bf_isabella", "bm_george", "bm_fable", "hf_alpha", "hf_beta", "hm_omega", "hm_psi"),
]


@lru_cache(maxsize=100)  # Many texts are said in every interview
def create_audio(text: str, voice: str = settings.voice) -> bytes:
    """Returns an MP3 file of the text."""
    tokenizer, model = _load_model()
    styles = _load_voice(voice)
    parts = []
    # The model can only read a limited length at once.
    for sounds in split_phonemes(tokenizer.phonemize(text, "en-gb" if voice[0] == "b" else "en-us")):
        tokens = tokenizer.tokenize(sounds)
        inputs = {
            "input_ids": np.array([[0, *tokens, 0]], dtype=np.int64),
            "style": styles[len(tokens) - 1],
            "speed": np.array([settings.voice_speed], dtype=np.float32),
        }
        parts += [trim(model.run(None, inputs)[0].ravel())[0], PAUSE]
    file = io.BytesIO()
    soundfile.write(file, np.concatenate(parts), SAMPLE_RATE, format="MP3")
    return file.getvalue()


@lru_cache
def _load_model() -> tuple[Tokenizer, InferenceSession]:
    return Tokenizer(), InferenceSession(
        _download("onnx/model_fp16.onnx"), providers=["CPUExecutionProvider"]
    )


@lru_cache
def _load_voice(name: str) -> np.ndarray:
    """One style for each possible number of tokens."""
    return np.fromfile(_download(f"voices/{name}.bin"), dtype=np.float32).reshape(-1, 1, 256)


def _download(file: str) -> str:
    folder = MODELS_FOLDER / MODEL.split("/")[1]
    # On the live site nothing can be written, so files that exist are not checked for changes.
    if (folder / file).is_file():
        return str(folder / file)
    return hf_hub_download(MODEL, file, revision=REVISION, local_dir=folder)


if __name__ == "__main__":
    print("Downloading the voice model, about 165 MB. This happens only once.")
    folder = MODELS_FOLDER / "samples"
    folder.mkdir(parents=True, exist_ok=True)
    for name in dict.fromkeys([*SAMPLE_VOICES, settings.voice]):
        (folder / f"{name}.mp3").write_bytes(create_audio(SAMPLE_TEXT, name))
        print(f"Created a sample of {name}")
    print(f"Listen to them in {folder}, then write the name of the best one after VOICE= in .env.")
