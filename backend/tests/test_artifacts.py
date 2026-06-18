from io import BytesIO

from modelvault.services.artifacts import spool_and_hash


def test_spool_and_hash_is_content_addressed():
    stream, digest, size = spool_and_hash(BytesIO(b"model weights"))

    assert digest == "a2d42c4aa884e21216cbb8da4c7ba2fcf9b6033b2331666e666145c24caf7a38"
    assert size == len(b"model weights")
    assert stream.read() == b"model weights"
