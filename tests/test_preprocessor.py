from PIL import Image

from preprocessor import load_and_preprocess


def test_preprocessor_returns_normalized_rgb_matrix(tmp_path):
    image_path = tmp_path / "sample.png"
    image = Image.new("RGB", (16, 12), color=(255, 0, 0))
    image.save(image_path)

    matrix, shape = load_and_preprocess(str(image_path))

    assert matrix.ndim == 2
    assert matrix.shape[1] == 3
    assert matrix.min() >= 0.0
    assert matrix.max() <= 1.0
    assert shape == (12, 16, 3)
