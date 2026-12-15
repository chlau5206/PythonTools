# 🔍 Setup: Disassembling if vs ternary vs max()

import dis

def variant_if(price, min_price, max_profit):
    if price < min_price:
        min_price = price
    elif price - min_price > max_profit:
        max_profit = price - min_price
    return max_profit

def variant_ternary(price, min_price, max_profit):
    min_price = price if price < min_price else min_price
    max_profit = price - min_price if price - min_price > max_profit else max_profit
    return max_profit

def variant_max(price, min_price, max_profit):
    min_price = min(min_price, price)
    max_profit = max(max_profit, price - min_price)
    return max_profit

print("IF variant:")
dis.dis(variant_if)

print("\nTernary variant:")
dis.dis(variant_ternary)

print("\nMax() variant:")
dis.dis(variant_max)


"""


🔬 What You’ll See
- variant_if: fewer instructions, mostly COMPARE_OP, POP_JUMP_IF_FALSE, and direct assignments.
- variant_ternary: more stack juggling — BUILD_TUPLE, COMPARE_OP, POP_JUMP_IF_FALSE, LOAD_FAST, LOAD_CONST, etc.
- variant_max: includes LOAD_GLOBAL for max() and min(), which adds overhead due to function calls.

"""