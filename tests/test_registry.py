import pytest

from data.registry import RegistryError, get_dataset, load_registry

BASE = """datasets:
  ds:
    source: generated
    version: "1.0"
    license: internal
    root: ${DATA_ROOT}/bottle
    seed: 20260110
    modules: [M1]
    access: sealed_test
"""


def _write(tmp_path, text=BASE):
    path = tmp_path / "registry.yaml"
    path.write_text(text)
    return path


def test_root_expansion(tmp_path):
    datasets = load_registry(_write(tmp_path), data_root="/data")
    assert datasets["ds"]["root"] == "/data/bottle"
    assert datasets["ds"]["license"] == "internal"


def test_missing_data_root_rejected(tmp_path):
    with pytest.raises(RegistryError, match="DATA_ROOT"):
        load_registry(_write(tmp_path))


def test_licence_required(tmp_path):
    text = BASE.replace("    license: internal\n", "")
    with pytest.raises(RegistryError, match="licence"):
        load_registry(_write(tmp_path, text), data_root="/data")


def test_access_value_validated(tmp_path):
    text = BASE.replace("access: sealed_test", "access: public")
    with pytest.raises(RegistryError, match="access"):
        load_registry(_write(tmp_path, text), data_root="/data")


def test_unknown_dataset_rejected(tmp_path):
    with pytest.raises(RegistryError, match="unknown dataset_id"):
        get_dataset(_write(tmp_path), "nope", data_root="/data")
