"""Custom Binary Min-Heap implementation for Dijkstra and A* priority queues."""

from typing import Generic, List, Optional, Tuple, TypeVar

T = TypeVar("T")


class MinHeap(Generic[T]):
    """Binary Min-Heap supporting O(log V) push and pop operations."""

    def __init__(self) -> None:
        self._heap: List[Tuple[float, int, T]] = []
        self._seq: int = 0

    def __len__(self) -> int:
        return len(self._heap)

    @property
    def size(self) -> int:
        return len(self._heap)

    def push(self, key: T, priority: float) -> None:
        self._seq += 1
        self._heap.append((priority, self._seq, key))
        i = len(self._heap) - 1
        while i > 0:
            parent = (i - 1) >> 1
            if self._heap[parent][0] <= self._heap[i][0]:
                break
            self._heap[parent], self._heap[i] = self._heap[i], self._heap[parent]
            i = parent

    def pop(self) -> Optional[Tuple[float, T]]:
        if not self._heap:
            return None
        top_priority, _, top_key = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            i = 0
            n = len(self._heap)
            while True:
                left = 2 * i + 1
                right = left + 1
                smallest = i
                if left < n and self._heap[left][0] < self._heap[smallest][0]:
                    smallest = left
                if right < n and self._heap[right][0] < self._heap[smallest][0]:
                    smallest = right
                if smallest == i:
                    break
                self._heap[smallest], self._heap[i] = self._heap[i], self._heap[smallest]
                i = smallest
        return top_priority, top_key

    def snapshot(self, limit: int = 12) -> List[dict]:
        """Returns heap elements sorted for visualization without mutating heap state."""
        ordered = sorted(self._heap, key=lambda item: (item[0], item[1]))[:limit]
        return [{"node": item[2], "priority": round(item[0], 2)} for item in ordered]
