class Node:
    def __init__(self, key=None, value=None):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None

class LRUCache:
    def __init__(self, capacity=100):
        if capacity <= 0:
            raise ValueError("Invalid capacity")

        self.capacity = capacity
        self.cache = {}

        self.head = Node()
        self.tail = Node()

        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _add(self, node):
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node

    def get(self, key):
        if key not in self.cache:
            return None

        node = self.cache[key]
        self._remove(node)
        self._add(node)

        return node.value

    def put(self, key, value):
        if key in self.cache:
            self._remove(self.cache[key])

        node = Node(key, value)
        self.cache[key] = node
        self._add(node)

        if len(self.cache) > self.capacity:
            oldest = self.tail.prev
            self.delete(oldest.key)

    def delete(self, key):
        if key in self.cache:
            node = self.cache.pop(key)
            self._remove(node)

if __name__ == "__main__":
    cache = LRUCache(2)

    cache.put("a", "Link A")
    cache.put("b", "Link B")

    print(cache.get("a"))

    cache.put("c", "Link C")

    print(cache.get("b"))
    print(cache.get("c"))