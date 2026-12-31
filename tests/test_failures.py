import argparse
import gzip

import pytest

from wipertools.fastq_gather import GatherFastq
from wipertools.fastq_scatter import SplitFastq
from wipertools.fastq_wiper import FastqWiper
from wipertools.report_gather import GatherReport


def scatter_args(fastq, out_folder, opsys):
    return argparse.Namespace(fastq=str(fastq), num_splits=2, prefix="reads", suffix=None,
                              ext="fastq.gz", out_folder=str(out_folder), os=opsys)


@pytest.mark.parametrize("opsys", ["unix", "cross_platform"])
def test_scatter_fails_on_missing_input(tmp_path, opsys):
    with pytest.raises(SystemExit) as error:
        SplitFastq().run(scatter_args(tmp_path / "missing.fastq.gz", tmp_path / "chunks", opsys))

    assert error.value.code == 1
    assert not (tmp_path / "chunks").exists()


def test_scatter_fails_on_existing_folder(tmp_path):
    (tmp_path / "reads.fastq").write_bytes(b"@read1\nACGT\n+\nIIII\n")

    with pytest.raises(SystemExit) as error:
        SplitFastq().run(scatter_args(tmp_path / "reads.fastq", tmp_path, "cross_platform"))

    assert error.value.code == 1


@pytest.mark.parametrize("opsys", ["unix", "cross_platform"])
def test_gather_fails_on_missing_input(tmp_path, opsys):
    args = argparse.Namespace(in_fastq=[str(tmp_path / "missing.fastq.gz")],
                              out_fastq=str(tmp_path / "out.fastq"), prefix=None, os=opsys)

    with pytest.raises(SystemExit) as error:
        GatherFastq().run(args)

    assert error.value.code == 1


@pytest.mark.parametrize("report_file", [True, False])
def test_wiper_and_reportgather_accept_an_empty_file(tmp_path, report_file):
    fastq = tmp_path / "empty.fastq.gz"
    fastq.write_bytes(gzip.compress(b""))
    report = tmp_path / "empty.report" if report_file else None

    FastqWiper().run(argparse.Namespace(fastq_in=str(fastq), fastq_out=str(tmp_path / "wiped.fastq"),
                                        report=report and str(report), log_frequency=100, alphabet="ACGTN"))

    assert (tmp_path / "wiped.fastq").read_bytes() == b""
    if report:
        final = tmp_path / "final.report"
        GatherReport().run(argparse.Namespace(reports=[str(report), str(report)], final_report=str(final)))
        assert "Total lines: 0\n" in final.read_text()
