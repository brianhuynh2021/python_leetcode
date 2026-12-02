
def count_pairs(arr):
    n = len(arr)
    
    count = 0
    result = []
    for i in range(n):
        for j in range(i+1, n):
            if arr[i] == arr[j]:
                count += 1
                result.append((i, j))
                
    return result, count

def count_pairs_optimize(arr):
    # This we use combinations
    # # Với mỗi giá trị xuất hiện k lần, số cặp là k * (k - 1) / 2.
    frequency = {}
    count = 0
    for num in arr:
        count += frequency.get(num, 0)
        frequency[num] = frequency.get(num, 0) + 1

    return count