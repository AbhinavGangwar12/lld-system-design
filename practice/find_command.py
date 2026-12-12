from abc import ABC, abstractmethod 
from dataclasses import dataclass, field 

@dataclass
class FileNode:
    name: str 
    size: str 
    is_dir: bool = False 
    children: list['FileNode'] = field(default_factory=list)

class Filter(ABC):
    @abstractmethod
    def matches(sellf, f: FileNode) -> bool: ...

class MinSizeFilter(Filter):
    def __init__(self, min_bytes: int):
        self.min_bytes = min_bytes
    def matches(self, f: FileNode) -> bool:
        return not f.is_dir and f.size >= self.min_bytes

class ExtensionFilter(Filter):
    def __inti__(self, ext: str):
        self.ext = ext 

    def matches(self, f: FileNode) -> bool:
        return not f.is_dir and f.name.endswith(self.ext)

class AndFilter(Filter):
    def __init__(self, filters: list[Filter]):
        self.filters = filters
    def matches(self, f: FileNode) -> bool:
        return all(flt.matches(f) for flt in self.filters)

class FileFinder:
    def search(self, root: FileNode, criteria: Filter) -> list[FileNode]:
        results = []
        stack = [root]
        while stack:
            node = stack.pop()
            if criteria.matches(node):
                results.append(node)
            stack.extend(node.children)
        return results
