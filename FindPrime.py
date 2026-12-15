''' Find Prime in n (not included n)

'''
import math 
def FindPrime(n:int) -> list[int]:
    # Sieve of Eratostenes' Algo
    isPrime = list()
    primes = list()
    sqrtN = math.sqrt(n)

    for i in range(2, n ): 
        isPrime.append(i)

    if n < 2 : return 0
    for i in range (2, len(n)):
        if isPrime.index(i) >= 0:
            primes.append(i)
            j = 2
            while (i * j < n and i < sqrtN):
                isPrime.remove(i * j)
                j += 1

    return primes

print (FindPrime(5))
