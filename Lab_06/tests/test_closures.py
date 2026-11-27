from closures import make_counter, make_normalizer


def test_counters_keep_independent_state() -> None:
    first = make_counter(10)
    second = make_counter()
    assert (first(), second(), first(), second()) == (11, 1, 12, 2)


def test_normalizers_remember_settings() -> None:
    assert make_normalizer()("  PyTHon\t Basics ") == "python basics"
    assert make_normalizer(False)("  PyTHon  ") == "PyTHon"
