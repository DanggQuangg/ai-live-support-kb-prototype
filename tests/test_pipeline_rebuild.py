"""Opt-in reproduction from local WixQA and FastEmbed caches, in an empty workspace."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(os.getenv("RUN_REBUILD") != "1", reason="Requires the WixQA and BGE caches")
def test_rebuild_offline(tmp_path):
    for directory in ("src", "scripts"):
        shutil.copytree(ROOT / directory, tmp_path / directory, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / ".cache/fastembed", tmp_path / ".cache/fastembed")
    env = dict(os.environ, PYTHONPATH=str(tmp_path), PYTHONIOENCODING="utf-8",
               HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1")
    env.setdefault("HF_HOME", str(ROOT / ".cache/huggingface"))
    for step in ("build_kb", "eval_week1_retrieval", "build_week2_cases",
                 "build_week2_kb_index", "build_week2_blueprint",
                 "build_week2_q2_pairs", "finalize_week2_dataset"):
        subprocess.run([sys.executable, "-m", "scripts." + step], cwd=tmp_path,
                       env=env, check=True, timeout=900)

    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))

    for path in (ROOT / "data").rglob("*.jsonl"):
        assert path.read_text(encoding="utf-8") == (tmp_path / path.relative_to(ROOT)).read_text(encoding="utf-8")
    for folder in ("data/kb_v1", "data/cases_v1/kb_index"):
        np.testing.assert_allclose(np.load(ROOT / folder / "embeddings.npy"),
                                   np.load(tmp_path / folder / "embeddings.npy"), atol=1e-5)
    for name in ("data/cases_v1/blueprint.json", "data/cases_v1/manifest.json",
                 "data/cases_v1/inter_annotator_10_answer_key.json"):
        expected, actual = load(ROOT / name), load(tmp_path / name)
        for obj in (expected, actual):
            obj.pop("created_at_utc", None)
        assert expected == actual
    report = "reports/week1_retrieval_eval.json"
    for key in ("hits_at_k", "all_gold_found_count", "mrr_at_k"):
        assert load(tmp_path / report)[key] == load(ROOT / report)[key]
