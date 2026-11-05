"""
Problem:

Given a list of numbers, return whether any two sums to k. For example, given
[10, 15, 3, 7] and k of 17, return true since 10 + 7 is 17.

Bonus: Can you do this in one pass?
"""


def two_sum(a: list, k: int):
    n = len(a)
    for i in range(n):
        for j in range(i+1, n):
            if a[i] + a[j] == k:
                return [i, j]
    return []

def two_sum_optimized(a: list, k : int):
    seen = {}
    n = len(a)
    for i in range(n):
        target = k - a[i]
        if target in seen:
            return [i, seen[target]]
        seen[a[i]] = i
    return []

def pair_with_target_sum(nums: list, k: int)->list:
    n = len(nums)
    for i in range(n):
        for j in range(i+1, n):
            if nums[i] + nums[j] == k:
                return [i, j]
    return []

def pair_with_target_sum(nums: list, k: int)->list:
    left = 0
    right = len(nums) - 1
    while left < right:
        S = nums[left] + nums[right]
        if  S == k:
            return [left, right]
        elif S > k:
            right -= 1
        else:
            left += 1
    return []
if __name__== "__main__":
    print(two_sum([3, 4, 2], 6))
    print(two_sum_optimized([3, 4, 2], 6))