import gzip
import re

import pytest

from wipertools.fastq_scatter import SplitFastq


def record(i: int) -> bytes:
    # The quality line starts with "@" on purpose: it must not be taken for a header
    return f"@read{i}\nACGTACGT\n+\n@IIIIIII\n".encode()


RECORDS = b"".join(record(i) for i in range(11))


def split(tmp_path, data: bytes, opsys: str, in_ext: str, out_ext: str, splits: int) -> list[bytes]:
    fastq = tmp_path / f"reads.{in_ext}"
    fastq.write_bytes(gzip.compress(data) if in_ext.endswith(".gz") else data)

    out = tmp_path / "chunks"
    out.mkdir()
    function = SplitFastq.split_on_unix if opsys == "unix" else SplitFastq.split_cross_platform
    function(str(fastq), splits, "reads", "", out_ext, str(out))

    return [
        gzip.decompress(p.read_bytes()) if p.name.endswith(".gz") else p.read_bytes()
        # by chunk number: "10-of-20" comes after "2-of-20"
        for p in sorted(out.iterdir(), key=lambda p: int(re.search(r"_(\d+)", p.name)[1]))
    ]


def assert_cut_between_records(chunks: list[bytes], data: bytes):
    assert b"".join(chunks) == data
    for chunk in chunks:
        lines = chunk.splitlines()
        assert lines[0].startswith(b"@read") and lines[2] == b"+"


@pytest.mark.parametrize("opsys", ["unix", "cross_platform"])
@pytest.mark.parametrize("in_ext", ["fastq", "fastq.gz"])
@pytest.mark.parametrize("out_ext", ["fastq", "fastq.gz"])
@pytest.mark.parametrize("splits", [1, 2, 3, 4, 20])
def test_chunks_hold_whole_records(tmp_path, opsys, in_ext, out_ext, splits):
    chunks = split(tmp_path, RECORDS, opsys, in_ext, out_ext, splits)

    assert_cut_between_records(chunks, RECORDS)
    assert all(len(chunk.splitlines()) % 4 == 0 for chunk in chunks)
    assert len(chunks) <= splits


@pytest.mark.parametrize("opsys", ["unix", "cross_platform"])
@pytest.mark.parametrize("in_ext", ["fastq", "fastq.gz"])
@pytest.mark.parametrize("missing_line", range(8))
@pytest.mark.parametrize("splits", [2, 3, 4])
def test_damaged_file_is_cut_between_records(tmp_path, opsys, in_ext, missing_line, splits):
    # One line less: the following records are no longer aligned to multiples of 4 lines
    lines = RECORDS.splitlines(keepends=True)
    del lines[missing_line]
    # ... and the last one is truncated
    data = b"".join(lines[:-2])

    chunks = split(tmp_path, data, opsys, in_ext, "fastq", splits)

    assert b"".join(chunks) == data
    # The first chunk starts where the file does, which may be the damaged record itself
    for chunk in chunks[1:]:
        head = chunk.splitlines()
        assert head[0].startswith(b"@read") and head[2] == b"+"


@pytest.mark.parametrize("opsys", ["unix", "cross_platform"])
def test_empty_file_gives_no_chunks(tmp_path, opsys):
    assert split(tmp_path, b"", opsys, "fastq", "fastq", 2) == []
