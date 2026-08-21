from main import process_image_file

def test_unsupported_extension(tmp_path):
    txt_file = tmp_path / "data.txt"
    txt_file.write_text("not an image")
    assert process_image_file(txt_file, tmp_path) is None

def test_hidden_file(tmp_path):
    hidden_file = tmp_path / ".DS_Store"
    hidden_file.write_text("system file")
    assert process_image_file(hidden_file, tmp_path) is None