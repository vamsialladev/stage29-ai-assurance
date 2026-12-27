from __future__ import annotations

import shutil

import pytest

from meridian import paths
from meridian.core import scenario
from meridian.stages import s23_pipeline as pipeline


@pytest.fixture(scope="session")
def base():
    return scenario.load_baseline(paths.CONFIG / "baseline.json")


@pytest.fixture
def assumptions(base):
    return dict(base["assumptions"])


@pytest.fixture(scope="session")
def demo_run(tmp_path_factory):
    """One full demo in a temporary folder: (summary, output folder, database path)."""
    root = tmp_path_factory.mktemp("demo")
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"


@pytest.fixture(scope="session")
def demo24_run(demo_run, tmp_path_factory):
    """Stage 24's demo on a copy of Stage 23's, as `python -m meridian demo` runs them one after the other."""
    from meridian.stages import s24_pipeline
    root = tmp_path_factory.mktemp("demo24")
    shutil.copytree(demo_run[1], root, dirs_exist_ok=True)
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = s24_pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"


@pytest.fixture(scope="session")
def demo28_run(demo24_run, tmp_path_factory):
    """Stage 28's demo on a copy of Stage 24's: (results, output folder, database path)."""
    from helpers import copy_db

    from meridian.stages import s28_pipeline
    root = tmp_path_factory.mktemp("demo28")
    shutil.copytree(demo24_run[1], root, dirs_exist_ok=True)
    copy_db(demo24_run[2], root / "demo.db")
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = s28_pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"


@pytest.fixture(scope="session")
def demo22_run(demo28_run, tmp_path_factory):
    """Stage 22's demo on a copy of Stage 28's: (results, output folder, database path)."""
    from helpers import copy_db

    from meridian.stages import s22_pipeline
    root = tmp_path_factory.mktemp("demo22")
    shutil.copytree(demo28_run[1], root, dirs_exist_ok=True)
    copy_db(demo28_run[2], root / "demo.db")
    # The published verdicts, as in the repository. Stage 29 judges what Stage 22 submits, so its file is one run older.
    shutil.copytree(paths.ROOT / "exports" / "stage-29", root / "exports" / "stage-29")
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = s22_pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"


@pytest.fixture(scope="session")
def demo29_run(demo22_run, tmp_path_factory):
    """Stage 29's demo on a copy of Stage 22's: (results, output folder, database path)."""
    from helpers import copy_db

    from meridian.stages import s29_pipeline
    root = tmp_path_factory.mktemp("demo29")
    shutil.copytree(demo22_run[1], root, dirs_exist_ok=True)
    copy_db(demo22_run[2], root / "demo.db")
    mp = pytest.MonkeyPatch()
    mp.setenv("MERIDIAN_OUT", str(root))
    try:
        out = s29_pipeline.demo(root / "demo.db")
    finally:
        mp.undo()
    return out, root, root / "demo.db"


@pytest.fixture
def db(tmp_path):
    d = pipeline.open_store(tmp_path / "t.db")
    yield d
    d.close()
