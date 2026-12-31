# FastqWiper

[![codecov](https://codecov.io/gh/mazzalab/fastqwiper/graph/badge.svg?token=5V4AQTK619)](https://codecov.io/gh/mazzalab/fastqwiper) [![GitHub issues](https://img.shields.io/github/issues-raw/mazzalab/fastqwiper)](https://github.com/mazzalab/fastqwiper/issues) [![Bioconda version](https://anaconda.org/bioconda/wipertools/badges/version.svg)](https://anaconda.org/bioconda/wipertools) [![Bioconda downloads](https://anaconda.org/bioconda/wipertools/badges/downloads.svg)](https://anaconda.org/bioconda/wipertools)

`FastqWiper` **drops** or **fixes** the uncompliant lines of FASTQ files. It ships as `wipertools`, a small suite that also splits FASTQ files into chunks and gathers the results.

`wipertools` reads files that can be decompressed from start to end. To recover **corrupted** `fastq.gz` files, remove unpaired reads and settle the interleaving of paired-end files, use the [nf-core/fastqrepair](https://nf-co.re/fastqrepair) pipeline, which runs `wipertools` together with `gzrt` and `BBMap`.

* Compatibility: Python ≥3.10
* OS: Linux, macOS and Windows (on Windows use the default `--os cross_platform`; `--os unix` needs `gzip`, `cat` and `zcat`)

## Installation

With Conda (or Mamba):

```
conda create -n wipertools -c conda-forge -c bioconda wipertools
conda activate wipertools
wipertools --help
```

From the source code:

```
pip install git+https://github.com/mazzalab/fastqwiper.git
```

As a container:

```
docker run --rm -v "$PWD:/data" -w /data quay.io/biocontainers/wipertools:1.1.6--pyhdfd78af_0 wipertools --help
```

The older `fastqwiper` packages (PyPI, Docker Hub and the `bfxcss` Conda channel) are no longer updated.

## Usage

```
wipertools {fastqwiper,fastqscatter,fastqgather,reportgather} ...
```

Every subcommand accepts `-h` and `-v`. Input and output files may be `.fastq`, `.fq`, `.fastq.gz` or `.fq.gz`.

### fastqwiper: clean a FASTQ file

```
wipertools fastqwiper -i sample.fastq.gz -o sample_wiped.fastq.gz -r sample.report
```

| Option | Description |
| --- | --- |
| `-i`, `--fastq_in` | FASTQ file to be wiped (required) |
| `-o`, `--fastq_out` | Wiped FASTQ file (required) |
| `-r`, `--report` | Quality report file. Printed on screen if not specified |
| `-f`, `--log_frequency` | Lines between two status messages (default: 500000) |
| `-a`, `--alphabet` | Characters allowed in the sequence lines (default: `ACGTN`) |

### fastqscatter: split a FASTQ file

Splits a file into chunks, cutting only between records.

```
wipertools fastqscatter -f sample.fastq.gz -n 4 -p sample -o chunks
```

| Option | Description |
| --- | --- |
| `-f`, `--fastq` | FASTQ file to be split (required) |
| `-n`, `--num_splits` | Number of chunks (required) |
| `-p`, `--prefix` | Prefix of the chunk names (required) |
| `-s`, `--suffix` | Suffix of the chunk names |
| `-e`, `--ext` | Extension of the chunks (default: `fastq.gz`; with `--os unix` only compression follows it) |
| `-o`, `--out_folder` | Output folder, which must not exist yet (default: `./chunks`) |
| `-O`, `--os` | `cross_platform` (default) or `unix`, which also reads what it can of a damaged `.gz` file |

### fastqgather: join FASTQ files

```
wipertools fastqgather -i chunks/sample_*.fastq.gz -o sample.fastq.gz
```

| Option | Description |
| --- | --- |
| `-i`, `--in_fastq` | FASTQ files to be joined, in this order (required) |
| `-o`, `--out_fastq` | Resulting file (required) |
| `-p`, `--prefix` | Join only the files whose path starts with this prefix |
| `-O`, `--os` | `cross_platform` (default) or `unix` |

### reportgather: sum fastqwiper reports

```
wipertools reportgather -r chunk1.report chunk2.report -f sample.report
```

| Option | Description |
| --- | --- |
| `-r`, `--reports` | Report files (required) |
| `-f`, `--final_report` | Resulting report (required) |

## Development

```
git clone https://github.com/mazzalab/fastqwiper.git
cd fastqwiper
python -m wipertools.main --help
pytest tests
```

Bug reports and contributions: [issues](https://github.com/mazzalab/fastqwiper/issues)

# Author
**Tommaso Mazza**  
[![X](https://img.shields.io/badge/X-%23000000.svg?style=for-the-badge&logo=X&logoColor=white)](https://twitter.com/irongraft) [![LinkedIn](https://img.shields.io/badge/linkedin-%230077B5.svg?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/tommasomazza/)

Laboratory of Bioinformatics</br>
Fondazione IRCCS Casa Sollievo della Sofferenza</br>
Viale Regina Margherita 261 - 00198 Roma IT</br>
Tel: +39 06 44160526 - Fax: +39 06 44160548</br>
E-mail: t.mazza@operapadrepio.it</br>
Web page: http://www.css-mendel.it</br>
Web page: http://bioinformatics.css-mendel.it</br>
