"""
Offline revision-pinned model loading.

Research use only.
Not clinically validated.
"""

import os
import json
import re
import time
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache

# Configure offline behavior before model imports.

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import numpy as np

from huggingface_hub import snapshot_download
from sentence_transformers import (
    SentenceTransformer,
    CrossEncoder
)


@dataclass(frozen=True)
class ModelBundle:

    embedding_model: object
    nli_model: object

    embedding_snapshot: str
    nli_snapshot: str

    embedding_revision: str
    nli_revision: str

    embedding_load_seconds: float
    nli_load_seconds: float


def read_config(config_path):

    config_path = Path(config_path).resolve()

    with config_path.open(
        "r",
        encoding="utf-8"
    ) as file:

        config = json.load(file)

    for key in ["embedding_model", "nli_model"]:

        specification = config[key]

        revision = specification["revision"]

        if not re.fullmatch(
            r"[0-9a-f]{40}",
            revision
        ):

            raise ValueError(
                f"Invalid pinned revision for {key}"
            )

        if specification["local_files_only"] is not True:

            raise ValueError(
                f"Offline loading required for {key}"
            )

        if specification["device"] != "cpu":

            raise ValueError(
                f"Unexpected device for {key}"
            )

    return config


def resolve_cached_snapshot(specification):

    model_name = specification["name"]
    revision = specification["revision"]

    try:

        snapshot_path = Path(
            snapshot_download(
                repo_id=model_name,
                revision=revision,
                local_files_only=True
            )
        ).resolve()

    except Exception as error:

        raise RuntimeError(
            f"Required cached revision unavailable: "
            f"{model_name}@{revision}. "
            "No online fallback was attempted."
        ) from error

    if not snapshot_path.is_dir():

        raise FileNotFoundError(snapshot_path)

    if snapshot_path.name != revision:

        raise RuntimeError(
            f"Snapshot revision mismatch: "
            f"{snapshot_path}"
        )

    return snapshot_path


@lru_cache(maxsize=1)
def _load_models_cached(
    embedding_name,
    embedding_revision,
    nli_name,
    nli_revision,
    embedding_device,
    nli_device
):

    embedding_specification = {
        "name": embedding_name,
        "revision": embedding_revision
    }

    nli_specification = {
        "name": nli_name,
        "revision": nli_revision
    }

    embedding_snapshot = resolve_cached_snapshot(
        embedding_specification
    )

    nli_snapshot = resolve_cached_snapshot(
        nli_specification
    )

    start = time.perf_counter()

    embedding_model = SentenceTransformer(
        str(embedding_snapshot),
        device=embedding_device,
        local_files_only=True,
        trust_remote_code=False
    )

    embedding_seconds = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    nli_model = CrossEncoder(
        str(nli_snapshot),
        device=nli_device,
        local_files_only=True,
        trust_remote_code=False
    )

    nli_seconds = (
        time.perf_counter() - start
    )

    return ModelBundle(

        embedding_model=embedding_model,
        nli_model=nli_model,

        embedding_snapshot=str(
            embedding_snapshot
        ),

        nli_snapshot=str(
            nli_snapshot
        ),

        embedding_revision=embedding_revision,
        nli_revision=nli_revision,

        embedding_load_seconds=embedding_seconds,
        nli_load_seconds=nli_seconds

    )


def load_models(config_path):

    config = read_config(config_path)

    embedding = config["embedding_model"]
    nli = config["nli_model"]

    return _load_models_cached(

        embedding["name"],
        embedding["revision"],

        nli["name"],
        nli["revision"],

        embedding["device"],
        nli["device"]

    )


def validate_models(bundle):

    # Validate embedding model.

    sentences = [

        "Academic pressure can contribute to stress.",

        "School-related demands may increase stress.",

        "A computer keyboard contains several keys."

    ]

    embeddings = bundle.embedding_model.encode(

        sentences,

        normalize_embeddings=True,

        convert_to_numpy=True,

        show_progress_bar=False

    )

    embeddings = np.asarray(embeddings)

    if embeddings.shape != (3, 384):

        raise RuntimeError(
            f"Unexpected embedding shape: "
            f"{embeddings.shape}"
        )

    if not np.isfinite(embeddings).all():

        raise RuntimeError(
            "Non-finite embedding values detected."
        )

    norms = np.linalg.norm(
        embeddings,
        axis=1
    )

    if not np.allclose(
        norms,
        1.0,
        atol=1e-5
    ):

        raise RuntimeError(
            "Embedding normalization failed."
        )

    related_similarity = float(
        embeddings[0] @ embeddings[1]
    )

    unrelated_similarity = float(
        embeddings[0] @ embeddings[2]
    )

    if related_similarity <= unrelated_similarity:

        raise RuntimeError(
            "Semantic similarity smoke test failed."
        )

    # Validate NLI label mapping.

    label_mapping = {

        int(key): str(value).lower()

        for key, value in

        bundle.nli_model.model.config.id2label.items()

    }

    expected_mapping = {

        0: "contradiction",

        1: "entailment",

        2: "neutral"

    }

    if label_mapping != expected_mapping:

        raise RuntimeError(
            f"Unexpected NLI mapping: {label_mapping}"
        )

    # Validate NLI inference using simple diagnostic pairs.

    evidence = (
        "Academic pressure can contribute to stress."
    )

    pairs = [

        (
            evidence,
            "Academic pressure can contribute to stress."
        ),

        (
            evidence,
            "Academic pressure never contributes to stress."
        ),

        (
            evidence,
            "The school building has three floors."
        )

    ]

    expected_labels = [

        "entailment",

        "contradiction",

        "neutral"

    ]

    logits = np.asarray(

        bundle.nli_model.predict(

            pairs,

            show_progress_bar=False,

            convert_to_numpy=True,

            apply_softmax=False

        )

    )

    if logits.shape != (3, 3):

        raise RuntimeError(
            f"Unexpected NLI output shape: "
            f"{logits.shape}"
        )

    if not np.isfinite(logits).all():

        raise RuntimeError(
            "Non-finite NLI output detected."
        )

    # Numerically stable softmax.
    # These are model scores, not calibrated confidence.

    shifted = logits - np.max(
        logits,
        axis=1,
        keepdims=True
    )

    exponentials = np.exp(shifted)

    probabilities = exponentials / np.sum(
        exponentials,
        axis=1,
        keepdims=True
    )

    predicted_indices = np.argmax(
        logits,
        axis=1
    )

    nli_results = []

    for index, predicted_index in enumerate(
        predicted_indices
    ):

        predicted_index = int(predicted_index)

        predicted_label = label_mapping[
            predicted_index
        ]

        nli_results.append({

            "evidence": pairs[index][0],

            "claim": pairs[index][1],

            "expected_label": expected_labels[index],

            "predicted_label": predicted_label,

            "model_score": float(
                probabilities[
                    index,
                    predicted_index
                ]
            ),

            "passed": (
                predicted_label
                == expected_labels[index]
            )

        })

    passed_count = sum(

        result["passed"]

        for result in nli_results

    )

    return {

        "embedding_shape": list(
            embeddings.shape
        ),

        "embedding_normalization_passed": True,

        "related_similarity": related_similarity,

        "unrelated_similarity": unrelated_similarity,

        "semantic_similarity_passed": True,

        "nli_label_mapping": label_mapping,

        "nli_output_shape": list(
            logits.shape
        ),

        "nli_results": nli_results,

        "nli_tests_passed": passed_count,

        "nli_tests_total": len(pairs),

        "all_tests_passed": (
            passed_count == len(pairs)
        )

    }
