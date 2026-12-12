from abc import abstractmethod, ABC 

# Strategy Interface
class SortingStrategy(ABC):
    @abstractmethod
    def sort(self, array): ...

# Concrete Strategy
class BubbleSort(SortingStrategy):
    def sort(self, array):
        print("Bubble Sort Implemented on : ", array)
class QuickSort(SortingStrategy):
    def sort(self, array):
        print("Quick Sort Implemented on : ", array)
class MergeSort(SortingStrategy):
    def sort(self, array):
        print("Merge Sort Implemented on : ", array)

# Context
class SortingContext:
    def __init__(self, sorting_strategy: SortingStrategy):
        self.sorting_strategy = sorting_strategy

    def set_sorting_strategy(self, sorting_strategy: SortingStrategy):
        self.sorting_strategy = sorting_strategy

    def perform_sort(self, array):
        self.sorting_strategy.sort(array=array)    

# client
array1 = ["cpp","c","java","python3","csharp","html","css","javascript","php","cpp14","cobol","dart","go","julia","kotlin","lisp","matlab","node","objc","perl","r","rust","ruby","scala","swift","solidity","xml"]
sorting_context = SortingContext(BubbleSort())
sorting_context.perform_sort(array1)
