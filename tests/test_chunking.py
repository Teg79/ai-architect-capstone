from src.assistant.chunking import split_text


def test_split_text_basic():
    text = "abcdefghijklmnopqrstuvwxyz"
    chunks = split_text(text, chunk_size=10, chunk_overlap=2)
    assert len(chunks) == 3
    assert chunks[0] == "abcdefghij"
    assert chunks[1].startswith("ijklmnop")
    assert chunks[2].endswith("z")


def test_split_text_overlap_bounds():
    text = "0123456789"
    chunks = split_text(text, chunk_size=5, chunk_overlap=5)
    # overlap corrected to chunk_size//4 internally
    assert len(chunks) >= 2


def test_split_text_small_chunk():
    text = "abc"
    chunks = split_text(text, chunk_size=2, chunk_overlap=1)
    assert chunks == ["ab", "bc"]
