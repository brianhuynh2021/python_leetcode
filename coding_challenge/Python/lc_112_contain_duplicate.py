def contains_duplicate(nums: list[int]) -> bool:
    n = len(nums)
    
    for i in range(n):
        for j in range(i+1, n):
            if nums[i] == nums[j]:
                return True
    return False

def contains_duplicate_optimized(nums: list[int]) -> bool:
    return len(nums) > len(set(nums))
    # this one is quite good but not optimized much because it make all list to be hashmap and compare
    
def contain_duplicate_opt(nums: list[int]) -> bool:
    seen = set()
    
    for num in nums:
        if num in seen:
            return True
        seen.add(num)
    
    return False

if __name__=='__main__':
    print(contains_duplicate([1, 2, 3]))
    print(contains_duplicate([1, 2, 2]))
    print(contain_duplicate_opt([1, 2, 3]))
    print(contain_duplicate_opt([1, 2, 2]))