import io
import os
import sys
import gzip
import shutil
import logging
import argparse
import subprocess
from contextlib import contextmanager
from enum import auto, Enum
from itertools import islice
from wipertools.wipertool_abstract import WiperTool


class SplitFastq(WiperTool):
    def __init__(self):
        super().__init__("fastqscatter")
        logging.basicConfig(level=logging.DEBUG)

    # Inherited methods
    def set_parser(self, parser: argparse.ArgumentParser):
        if isinstance(parser, argparse.ArgumentParser):
            
            class OsEnum(Enum):
                UNIX = auto()
                CROSS_PLATFORM = auto()

            class FastqExtEnum(Enum):
                FASTQ = auto()
                FQ = auto()
                FASTQ_GZ = auto()
                FQ_GZ = auto()

            parser.add_argument(
                "-f",
                "--fastq",
                type=lambda s: WiperTool.file_choices(
                    [e.name.lower().replace("_", ".") for e in FastqExtEnum], s
                ),
                help="The FASTQ file to be split",
                required=True,
            )
            parser.add_argument(
                "-n", "--num_splits", type=int, help="Number of splits", required=True
            )
            parser.add_argument(
                "-p",
                "--prefix",
                help="The prefix of the names of the split files",
                required=True,
            )
            # Optional arguments
            parser.add_argument(
                "-s",
                "--suffix",
                nargs="?",
                help="The suffix of the names of the split files",
                required=False,
            )
            parser.add_argument(
                "-e",
                "--ext",
                help="The extension of the split files",
                default="fastq.gz",
                choices=[e.name.lower().replace("_", ".") for e in FastqExtEnum],
                required=False,
            )
            parser.add_argument(
                "-o",
                "--out_folder",
                help="The folder name where to put the splits",
                default=os.path.join(os.getcwd(), "chunks"),
                required=False,
            )
            parser.add_argument(
                "-O",
                "--os",
                help="Underlying OS (Default: %(default)s)",
                default="cross_platform",
                choices=[e.name.lower() for e in OsEnum],
                required=False,
            )
            # Add a version flag that prints the version and exits
            parser.add_argument(
                "-v",
                "--version",
                action="version",
                version=self.version(),
                help="Print the version and exit",
            )
        else:
            logging.critical(
                " Incorrect parser. set_parser accepts an instance of "
                + f"argparse.Namespace. Passed: {parser}"
            )
            raise ValueError(
                "Incorrect parser. set_parser accepts an instance of "
                + f"argparse.Namespace. Passed: {parser}"
            )

    def run(self, argv: argparse.Namespace):
        fastq: str = argv.fastq
        splits: int = argv.num_splits
        prefix: str = argv.prefix
        suffix: str = argv.suffix
        ext: str = argv.ext
        out_folder: str = argv.out_folder
        opsys: str = argv.os

        # Every failure exits with code 1, so that the caller does not take it for a success
        if not os.path.isfile(fastq):
            logging.critical(f"{fastq} does not exist or is not a file")
            sys.exit(1)

        if os.path.exists(out_folder):
            logging.critical(f" The destination folder ({out_folder}) is not empty. Aborted!")
            sys.exit(1)

        try:
            os.mkdir(out_folder)

            if opsys == "cross_platform":
                self.split_cross_platform(
                    fastq, splits, prefix, suffix, ext, out_folder
                )
            else:
                self.split_on_unix(fastq, splits, prefix,
                                   suffix, ext, out_folder)

        except PermissionError:
            logging.critical(f"Permission denied: Unable to create '{out_folder}'.")
            sys.exit(1)
        except Exception as e:
            logging.critical(f"An error occurred: {e}")
            sys.exit(1)

    # Utility methods and properties
    @staticmethod
    @contextmanager
    def open_fastq(file_path: str, system_gzip: bool = False):
        """Yields the binary content of a plain or gzipped FASTQ file."""
        if not file_path.endswith((".fastq.gz", ".fq.gz")):
            with open(file_path, "rb") as f:
                yield f
        elif system_gzip:
            # Unlike the gzip module, "gzip -dc" returns what it can of a damaged file
            with subprocess.Popen(["gzip", "-dc", file_path], stdout=subprocess.PIPE) as process:
                yield process.stdout
            if process.returncode != 0:
                logging.warning(f"gzip exited with code {process.returncode} while reading {file_path}")
        else:
            with gzip.open(file_path, "rb") as f:
                yield f

    @staticmethod
    def open_chunk(file_path: str):
        if file_path.endswith(".gz"):
            # mtime=0 makes the output reproducible
            return io.BufferedWriter(gzip.GzipFile(file_path, "wb", compresslevel=6, mtime=0))
        return open(file_path, "wb")

    @staticmethod
    def line_count(file_path: str, system_gzip: bool = False):
        with SplitFastq.open_fastq(file_path, system_gzip) as f:
            return sum(1 for _ in f)

    @staticmethod
    def is_record_start(lines: list[bytes]) -> bool:
        # A quality line may start with "@" too, but it is never followed, two lines below, by a "+" line
        return len(lines) == 3 and lines[0].startswith(b"@") and lines[2].startswith(b"+")

    @staticmethod
    def write_chunks(file_path: str, chunk_names: list[str], system_gzip: bool = False):
        """
        Splits a FASTQ file into at most len(chunk_names) files, cutting only right before a record.
        Lines are never dropped, added or modified, and no empty chunk is created.
        """
        records = (SplitFastq.line_count(file_path, system_gzip) + 3) // 4
        lines_per_chunk = -(-records // len(chunk_names)) * 4

        with SplitFastq.open_fastq(file_path, system_gzip) as f:
            pending = list(islice(f, 3))  # lines read ahead, not yet written

            for chunk_name in chunk_names[:-1]:
                if not pending:
                    break

                with SplitFastq.open_chunk(chunk_name) as chunk:
                    chunk.writelines(pending)
                    chunk.writelines(islice(f, lines_per_chunk - len(pending)))

                    # In a damaged file, records may not be aligned to 4 lines: move on to the next one
                    pending = list(islice(f, 3))
                    while pending and not SplitFastq.is_record_start(pending):
                        chunk.write(pending.pop(0))
                        pending.extend(islice(f, 1))

            if pending:
                with SplitFastq.open_chunk(chunk_names[-1]) as chunk:
                    chunk.writelines(pending)
                    shutil.copyfileobj(f, chunk)

    @staticmethod
    def split_on_unix(
        file_path: str, splits: int, prefix: str, suffix: str, ext: str, out_folder: str
    ):
        formatted_suffix = "_" + suffix if suffix else ""
        gz = ".gz" if ext.endswith(".gz") else ""
        chunk_names = [
            f"{out_folder}/{prefix}_{split:03d}{formatted_suffix}.fastq{gz}"
            for split in range(splits)
        ]

        SplitFastq.write_chunks(file_path, chunk_names, system_gzip=True)
        logging.info("Split operation completed successfully.")

    @staticmethod
    def split_cross_platform(
        file_path: str, splits: int, prefix: str, suffix: str, ext: str, out_folder: str
    ):
        formatted_suffix = "_" + suffix if suffix else ""
        chunk_names = [
            # zero-padded, so that the names sort in chunk order also with 10 chunks or more
            f"{out_folder}/{prefix}_{split:0{len(str(splits))}d}-of-{splits}{formatted_suffix}.{ext}"
            for split in range(1, splits + 1)
        ]

        SplitFastq.write_chunks(file_path, chunk_names)
        logging.info("Split operation completed successfully.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WiperTools FASTQ splitter")
    fs = SplitFastq()
    fs.set_parser(parser)

    args = parser.parse_args()
    fs.run(args)
