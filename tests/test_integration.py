import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


def test_main_creates_experiment_results_json(tmp_path):
    input_dir = tmp_path / "input"
    output_dir = tmp_path / "output"
    input_dir.mkdir()

    rng = np.random.default_rng(42)
    random_pixels = rng.integers(0, 256, size=(32, 32, 3), dtype=np.uint8)
    sample_image = Image.fromarray(random_pixels)
    sample_image.save(input_dir / "sample.png")

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "main.py"),
            "--input_dir",
            str(input_dir),
            "--output_dir",
            str(output_dir),
        ],
        check=True,
        cwd=str(ROOT),
    )

    result_path = output_dir / "experiment_results.json"
    assert result_path.exists()

    payload = json.loads(result_path.read_text(encoding="utf-8"))
    assert isinstance(payload, list)
    assert len(payload) == 1
    assert payload[0]["output"].endswith("compressed_sample.png")
