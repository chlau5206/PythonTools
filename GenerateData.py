## 1011. Capacity to ship packages within D days

import random
from typing import List

def GenData(size, scoop):
    output = []
    for i in range(size):
        output.append( random.randrange(1,scoop))
    #print (output)
    return output


size = 5
scoop = 10
data =  GenData(size, scoop)        

print ('>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>')
print (size, scoop, '\n', data )
print ('<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<')
