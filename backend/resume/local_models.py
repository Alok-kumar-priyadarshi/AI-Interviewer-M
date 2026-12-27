"""Two small AI models that run inside this service. They are downloaded once, into the models folder."""

from functools import lru_cache
from pathlib import Path

import numpy as np
from huggingface_hub import hf_hub_download
from onnxruntime import InferenceSession
from tokenizers import CompiledTokenizer, Tokenizer, Truncation

MODELS_FOLDER = Path(__file__).parent / "models"
MAX_TOKENS = 512

# The revision is fixed, so the models never change by themselves.
EMBEDDING_MODEL = (
    "Xenova/bge-small-en-v1.5",
    "ea104dacec62c0de699686887e3f920caeb4f3e3",
    "onnx/model_quantized.onnx",
)
INJECTION_MODEL = (
    "patronus-studio/wolf-defender-prompt-injection-small",
    "abe07c1cb4a50eee451db8a931f36b14ca3e3787",
    "onnx/int8_int4_embeddings_x86/model.onnx",
)
# The embedding model expects this text in front of a search, but not in front of the texts it searches.
SEARCH_PREFIX = "Represent this sentence for searching relevant passages: "


def embed_texts(texts: list[str]) -> list[list[float]]:
    return [_embed(text) for text in texts]


def embed_search(text: str) -> list[float]:
    return _embed(SEARCH_PREFIX + text)


def contains_injection(text: str) -> bool:
    """Whether a text tries to give instructions to an AI."""
    benign, injection = _run(INJECTION_MODEL, text)[0]
    return bool(injection > benign)


def _embed(text: str) -> list[float]:
    vector = _run(EMBEDDING_MODEL, text)[0][0]
    return (vector / np.linalg.norm(vector)).tolist()


def _run(model: tuple[str, str, str], text: str) -> np.ndarray:
    tokenizer, session = _load(*model)
    encoding = tokenizer.encode(text)
    values = {
        "input_ids": encoding.ids,
        "attention_mask": encoding.attention_mask,
        "token_type_ids": encoding.type_ids,
    }
    needed = {item.name for item in session.get_inputs()}
    inputs = {name: np.array([value], dtype=np.int64) for name, value in values.items() if name in needed}
    return session.run(None, inputs)[0]


@lru_cache
def _load(repository: str, revision: str, model_file: str) -> tuple[CompiledTokenizer, InferenceSession]:
    folder = MODELS_FOLDER / repository.split("/")[1]
    paths = [
        # On the live site nothing can be written, so files that exist are not checked for changes.
        str(folder / file)
        if (folder / file).is_file()
        else hf_hub_download(repository, file, revision=revision, local_dir=folder)
        for file in ("tokenizer.json", model_file)
    ]
    tokenizer = Tokenizer.from_file(paths[0])
    tokenizer.padding = None
    tokenizer.truncation = Truncation(max_length=MAX_TOKENS)
    return tokenizer.compile(), InferenceSession(paths[1], providers=["CPUExecutionProvider"])


if __name__ == "__main__":
    print("Downloading the models, about 180 MB. This happens only once.")
    embed_texts(["test"])
    contains_injection("test")
    print("The models are ready.")
