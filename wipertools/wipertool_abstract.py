from abc import ABC, abstractmethod
from argparse import Namespace, ArgumentTypeError
import json
import os


def load_versions() -> dict:
    """Reads versions.json: from the package when installed, from the root of a source checkout otherwise."""
    package = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(package, "versions.json")
    if not os.path.isfile(path):
        path = os.path.join(os.path.dirname(package), "versions.json")

    with open(path) as f:
        return json.load(f)


class WiperTool(ABC):
    name: str
    config: dict

    def __init__(self, name):
        self.name = name
        self.config = load_versions()

    @staticmethod
    def file_choices(choices: list[str], fname: str) -> str:
        if fname.lower().endswith(tuple(choices)):
            return fname
        else:
            raise ArgumentTypeError(
                f"File '{fname}' doesn't end with one of [{', '.join(choices)}]")

    def version(self):
        return self.config.get(self.name, "")

    @abstractmethod
    def set_parser(self, parser):
        pass

    @abstractmethod
    def run(self, argv: Namespace):
        pass
