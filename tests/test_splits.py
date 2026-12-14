from data.split import names_sha256, split_names


def _names(count: int) -> list[str]:
    return [f"{index:03d}.png" for index in range(count)]


def test_official_split_sizes():
    fit, normal_val = split_names(_names(209), seed=20260110)
    assert (len(fit), len(normal_val)) == (167, 42)


def test_split_is_deterministic():
    first = split_names(_names(209), seed=20260110)
    second = split_names(_names(209), seed=20260110)
    assert first == second


def test_split_is_disjoint_and_complete():
    names = _names(209)
    fit, normal_val = split_names(names, seed=20260110)
    assert set(fit).isdisjoint(normal_val)
    assert sorted(fit + normal_val) == sorted(names)
    assert fit == sorted(fit) and normal_val == sorted(normal_val)


def test_seed_changes_membership():
    _, first = split_names(_names(209), seed=20260110)
    _, second = split_names(_names(209), seed=20260111)
    assert first != second


def test_duplicate_names_rejected():
    try:
        split_names(["a.png", "a.png", "b.png"], seed=1)
    except ValueError as error:
        assert "duplicate" in str(error)
    else:
        raise AssertionError("duplicates were accepted")


def test_names_hash_is_order_independent():
    assert names_sha256(["b", "a"]) == names_sha256(["a", "b"])
    assert names_sha256(["a", "b"]) != names_sha256(["a", "c"])
