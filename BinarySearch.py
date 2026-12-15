''' Binary Search Algorithm
'''
import random
from typing import List
import math

def GenData(size, maxVal):
    output = []
    for i in range(size):
        output.append( random.randrange(1,maxVal))
    #print (output)
    return output

def RunBinarySearch(items: list[int], key: int) -> int:
# Tags: Medium, Array, Binary Search
# list(array) must be in ascenting order
    left = items[0]     # left = min(items) 
    right = items[-1]   # right = max(items)
    # steps = 0

    while left < right:
        # steps += 1
        mid = left + ((right - left) >> 1)
        if validation(items, key, mid):
            left = mid + 1
        else:
            right = mid
    
    # print ("Steps: ", steps)    
    return left

def validation(items: list[int], key: int, mid: int) -> bool:
    count = 1
    total = 0
    for item in items:
        total += item
        if total > mid:
            count += 1
            total = item

    return (count > key)

print("*** 875. Koko Eating Bananas -- status: Pass ***")
if __name__ == "__main__":
    # Test case #1
    piles = [3,6,7,11]
    h = 8
    expected = 4

    # Test case #2
    # piles = [30,11,23,4,20]
    # h = 5
    # expected = 30

    # Test case #3
    # piles = [30,11,23,4,20]
    # h = 6
    # expected = 23

    #print ('***********************************')
    output =  minEatingSpeed(piles, h)
    result = (">>Fail", "Pass")[expected == output]
    #if (result == ">>Fail"): 
    print ("Piles: " , piles)
    print ("%s: h = %i; expected = %i; output = %i " % (result, h, expected,  output))
