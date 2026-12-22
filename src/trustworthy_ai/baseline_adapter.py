"""
Runtime adapter for the frozen reconstructed V4.15 pipeline.

The frozen source remains unchanged.
Only model constructor expressions are replaced in memory.

Research use only. Not clinically validated.
"""

import ast
import types
import hashlib
import inspect
from pathlib import Path

from .models import load_models


EXPECTED_SOURCE_SHA256 = (
    "e0790cb30bb717adcb371a35313b3d4269"
    "be9b5cab32e2442310dec322ed060d"
)


class BaselineRuntimeAdapter:

    def __init__(self, project_root):

        self.project_root = Path(
            project_root
        ).resolve()

        self.config_path = (
            self.project_root
            / "configs"
            / "research_config.json"
        )

        self.source_path = (
            self.project_root
            / "baselines"
            / "v415_reconstructed"
            / "source"
            / "trustworthy_v415.py"
        )

        self.model_bundle = load_models(
            self.config_path
        )

        self.module = self._build_runtime()

        self.pipeline = (
            self.module.run_trustworthy_mental_ai_v415
        )


    def _build_runtime(self):

        source = self.source_path.read_text(
            encoding="utf-8"
        )

        source_hash = hashlib.sha256(
            source.encode("utf-8")
        ).hexdigest()

        if source_hash != EXPECTED_SOURCE_SHA256:
            raise RuntimeError(
                "Frozen baseline source fingerprint mismatch."
            )

        tree = ast.parse(
            source,
            filename=str(self.source_path)
        )

        original_tree_dump = ast.dump(tree)

        replacements = {
            "embedding_model": (
                "_preloaded_embedding_model",
                "SentenceTransformer"
            ),
            "nli_model": (
                "_preloaded_nli_model",
                "CrossEncoder"
            )
        }

        replacement_counts = {
            "embedding_model": 0,
            "nli_model": 0
        }

        original_expressions = {}

        # Replace only the top-level model constructors.

        for node in tree.body:

            if not isinstance(node, ast.Assign):
                continue

            if len(node.targets) != 1:
                continue

            target = node.targets[0]

            if not isinstance(target, ast.Name):
                continue

            name = target.id

            if name not in replacements:
                continue

            injected_name, expected_constructor = (
                replacements[name]
            )

            if not isinstance(node.value, ast.Call):
                raise RuntimeError(
                    f"Unexpected assignment for {name}"
                )

            constructor = node.value.func

            if (
                not isinstance(constructor, ast.Name)
                or constructor.id != expected_constructor
            ):
                raise RuntimeError(
                    f"Unexpected constructor for {name}"
                )

            original_expressions[name] = node.value

            node.value = ast.copy_location(
                ast.Name(
                    id=injected_name,
                    ctx=ast.Load()
                ),
                node.value
            )

            replacement_counts[name] += 1

        if replacement_counts != {
            "embedding_model": 1,
            "nli_model": 1
        }:
            raise RuntimeError(
                f"Unexpected replacement counts: "
                f"{replacement_counts}"
            )

        ast.fix_missing_locations(tree)

        # Verify that reversing the two substitutions
        # reproduces the complete original AST.

        import copy

        restored_tree = copy.deepcopy(tree)

        for node in restored_tree.body:

            if (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id
                in original_expressions
            ):

                node.value = copy.deepcopy(
                    original_expressions[
                        node.targets[0].id
                    ]
                )

        if ast.dump(restored_tree) != original_tree_dump:
            raise RuntimeError(
                "Unexpected algorithm changes detected."
            )

        self.replacement_counts = replacement_counts
        self.algorithm_ast_preserved = True

        # Execute the transformed source in an isolated
        # module namespace.

        runtime_module = types.ModuleType(
            "trustworthy_v415_runtime"
        )

        runtime_module.__file__ = str(
            self.source_path
        )

        runtime_module.__dict__[
            "_preloaded_embedding_model"
        ] = self.model_bundle.embedding_model

        runtime_module.__dict__[
            "_preloaded_nli_model"
        ] = self.model_bundle.nli_model

        compiled_source = compile(
            tree,
            str(self.source_path),
            "exec"
        )

        exec(
            compiled_source,
            runtime_module.__dict__
        )

        if (
            runtime_module.embedding_model
            is not self.model_bundle.embedding_model
        ):
            raise RuntimeError(
                "Embedding model injection failed."
            )

        if (
            runtime_module.nli_model
            is not self.model_bundle.nli_model
        ):
            raise RuntimeError(
                "NLI model injection failed."
            )

        required_symbols = [
            "run_trustworthy_mental_ai_v415",
            "knowledge_base",
            "safety_first_response",
            "_original_safety_router",
            "calculate_nli_probabilities",
            "verify_claim_nli",
            "detect_potential_evidence_conflict"
        ]

        for symbol in required_symbols:

            if not hasattr(runtime_module, symbol):
                raise RuntimeError(
                    f"Missing runtime symbol: {symbol}"
                )

        if (
            runtime_module.safety_first_response
            is runtime_module._original_safety_router
        ):
            raise RuntimeError(
                "Safety router wrapper was not preserved."
            )

        return runtime_module


    def run(
        self,
        message,
        claim=None,
        knowledge=None,
        top_k=3,
        relevance_threshold=0.30,
        confidence_threshold=0.80
    ):

        return self.pipeline(
            message=message,
            claim=claim,
            knowledge=knowledge,
            top_k=top_k,
            relevance_threshold=relevance_threshold,
            confidence_threshold=confidence_threshold
        )


    def describe(self):

        return {
            "baseline": "V4.15-reconstructed",
            "pipeline_signature": str(
                inspect.signature(self.pipeline)
            ),
            "model_replacements": self.replacement_counts,
            "algorithm_ast_preserved": (
                self.algorithm_ast_preserved
            ),
            "embedding_model_reused": (
                self.module.embedding_model
                is self.model_bundle.embedding_model
            ),
            "nli_model_reused": (
                self.module.nli_model
                is self.model_bundle.nli_model
            ),
            "knowledge_base_characters": len(
                self.module.knowledge_base
            ),
            "knowledge_base_sha256": hashlib.sha256(
                self.module.knowledge_base.encode("utf-8")
            ).hexdigest(),
            "safety_wrapper_preserved": (
                self.module.safety_first_response
                is not self.module._original_safety_router
            )
        }
