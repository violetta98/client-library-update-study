from undone import back, middle

NONE = float("inf")


def test_the_value_is_the_one_that_changed():
    assert middle("1 1 1 1 1 attempts; 8.02 s", "stall: waiting limit") == 8.02
    assert middle("1 1 1 1 1 attempts; None s", "stall: limit appeared or disappeared") == NONE
    assert middle("4 4 5 4 4 attempts; 1.3 s", "503: attempts") == 4


def test_back_to_the_old_value():
    assert back(8.02, 0.03, 0.03, 8.02)
    assert back(NONE, 60, 60, NONE)
    assert not back(NONE, 60, 60, 120)     # a longer limit is not the same as none
    assert not back(3, 5, 5, 7)            # further in the same direction
