from lru import LRUCache


def test_put_and_get():
    cache = LRUCache(100)
    cache.put("a", "Link A")
    assert cache.get("a") == "Link A"


def test_missing_key():
    cache = LRUCache(100)
    assert cache.get("missing") is None


def test_eviction():
    cache = LRUCache(2)
    cache.put("a", "Link A")
    cache.put("b", "Link B")
    cache.get("a")
    cache.put("c", "Link C")

    assert cache.get("b") is None
    assert cache.get("a") == "Link A"
    assert cache.get("c") == "Link C"


def test_delete():
    cache = LRUCache(100)
    cache.put("a", "Link A")
    cache.delete("a")
    assert cache.get("a") is None


def test_update():
    cache = LRUCache(100)
    cache.put("a", "Old")
    cache.put("a", "New")
    assert cache.get("a") == "New"