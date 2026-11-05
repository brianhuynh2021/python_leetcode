# def remove_duplicate(nums):


#         """
#         :type nums: List[int]
#         :rtype: int
#         """
#         return len(set(nums))
def remove_duplicate(nums):
    if not nums:
        return 0
    position = 0
    for i in range(1, len(nums)):
        if nums[i] != nums[position]:
            position += 1
            nums[position] = nums[i]
    print(nums)
    return position + 1


nums = [0, 0, 1, 1, 1, 2, 3, 3, 4]
k = remove_duplicate(nums)
print(k)
print(nums[:k])


def remove_duplicate_bruteforce(nums):
    result = []
    for x in nums:
        if x not in result:  # O(n) lookup each time!
            result.append(x)
    return result


def remove_duplicate_brute(nums: list)->list:
    unique = []
    for num in nums:
        if num not in unique:
            unique.append(num)
    return unique

def remove_duplicate_optimized(nums: list):
    if not nums:
        return 0
    slow = 0
    
    for fast in range(1, len(nums)):
         if nums[fast] != nums[slow]:
             slow += 1
             nums[slow] = nums[fast]
    k = slow + 1         
    return (k, nums[:k])

if __name__=='__main__':
    # result = remove_duplicate_bruteforce([0, 0, 1, 1, 1, 2, 3, 3, 4])
    # print(result)
    nums = [1, 1, 2, 2, 3, 3, 4]
    print(remove_duplicate_optimized)
    #print(remove_duplicate_brute(nums))