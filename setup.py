import os
from setuptools import setup, find_packages
from setuptools.command.build_py import build_py

version_string = os.environ.get("WIPERTOOLS_VERSION", "0.0.0.dev0")


class BuildWithVersions(build_py):
    """Puts versions.json, which the tools read at run time, inside the package."""

    def run(self):
        super().run()
        self.copy_file("versions.json", os.path.join(self.build_lib, "wipertools", "versions.json"))


setup(
    cmdclass={"build_py": BuildWithVersions},
    name="wipertools",
    version=version_string,
    packages=find_packages(exclude=("tests",)),
    # https://setuptools.pypa.io/en/latest/userguide/datafiles.html
    include_package_data=True,
    install_requires=[],
    entry_points={
        "console_scripts": [
            "wipertools=wipertools.main:main"
        ]
    },
    author="Tommaso Mazza",
    author_email="mazza.tommaso@gmail.com",
    description="A suite of programs that drop or fix pesky lines in FASTQ files and that split or merge FASTQ chunk files.",
    long_description=open("README.md").read(
    ) if os.path.exists("README.md") else "",
    long_description_content_type="text/markdown",
    url="https://github.com/mazzalab/fastqwiper",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: GNU General Public License v2 or later (GPLv2+)",
        "Operating System :: OS Independent",
    ],
    python_requires='>=3.10',
)
