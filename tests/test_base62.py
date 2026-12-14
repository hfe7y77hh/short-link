import pytest
from base62 import encode, decode


def test_zero():
    assert encode(0) == "0"
    assert decode("0") == 0


def test_boundary():
    assert encode(61) == "Z"
    assert encode(62) == "10"


def test_roundtrip():
    assert decode(encode(12345)) == 12345


def test_large_number():
    number = 10 ** 18
    assert decode(encode(number)) == number


def test_negative():
    with pytest.raises(ValueError):
        encode(-1)