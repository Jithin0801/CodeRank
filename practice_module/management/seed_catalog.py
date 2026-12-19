"""Problem catalogue for seed_big: 40 real problems, 10 variants each.

KIND decides the input: n (one integer), ab (two integers), nums (a list),
word, words. In the solution body, K is replaced by the variant's number and
`data` is the input split on whitespace. Expected outputs are never typed in:
seed_big runs the solution to get them.
"""

NUMS = "nums = [int(x) for x in data]\n"
N = "n = int(data[0])\n"
JOIN = 'return " ".join(str(x) for x in %s)'

# subtopic, kind, (low, high), difficulty, title, statement, solution body
CATALOG = {
    "Python Basics": [
        ("Multiples", "n", (20, 500), 1, "Sum of Multiples of K",
         "Given n, print the sum of all multiples of K from 1 to n.",
         N + "return sum(x for x in range(1, n + 1) if x % K == 0)"),
        ("Arithmetic", "n", (10, 9999), 1, "Quotient and Remainder by K",
         "Given n, print the quotient and the remainder of n divided by K.",
         N + 'return "%d %d" % (n // K, n % K)'),
        ("Conditionals", "n", (0, 15), 1, "Compare a Number with K",
         "Given n, print Above, Equal or Below depending on how n compares with K.",
         N + 'if n > K:\n    return "Above"\nif n == K:\n    return "Equal"\nreturn "Below"'),
        ("Loops", "n", (5, 40), 1, "Count Down in Steps of K",
         "Given n, print n, n - K, n - 2K and so on while the value is positive.",
         N + JOIN % "range(n, 0, -K)"),
    ],
    "Strings": [
        ("String Reversal", "word", (8, 20), 2, "Reverse Every K Characters",
         "Given a word, reverse each block of K characters and print the result.",
         's = data[0]\nparts = [s[i:i + K][::-1] for i in range(0, len(s), K)]\nreturn "".join(parts)'),
        ("Ciphers", "word", (5, 15), 2, "Caesar Shift by K",
         "Given a lowercase word, shift every letter forward by K places, wrapping after z.",
         's = data[0]\nreturn "".join(chr((ord(c) - 97 + K) % 26 + 97) for c in s)'),
        ("Word Counting", "words", (5, 9), 1, "Words Longer than K Letters",
         "Given a sentence, print how many words have more than K letters.",
         "return sum(1 for w in data if len(w) > K)"),
        ("Slicing", "word", (12, 24), 1, "Take Characters at Step K",
         "Given a word, print its first character and every Kth character after it.",
         "s = data[0]\nreturn s[0::K]"),
    ],
    "Arrays": [
        ("Array Searching", "nums", (0, 20), 1, "Count Numbers Above K",
         "Given a list of integers, print how many are greater than K.",
         NUMS + "return sum(1 for x in nums if x > K)"),
        ("Rotation", "nums", (1, 99), 2, "Rotate an Array Left by K",
         "Given a list of integers, rotate it left by K places and print it.",
         NUMS + "k = K % len(nums)\n" + JOIN % "nums[k:] + nums[:k]"),
        ("Sliding Window", "nums", (-20, 50), 2, "Largest Sum of K Neighbours",
         "Given a list of integers, print the largest sum of K consecutive values.",
         NUMS + "best = cur = sum(nums[:K])\nfor i in range(K, len(nums)):\n"
         "    cur += nums[i] - nums[i - K]\n    best = max(best, cur)\nreturn best"),
        ("Prefix Sums", "nums", (1, 60), 1, "Sum of the First K Numbers",
         "Given a list of integers, print the sum of its first K values.",
         NUMS + "return sum(nums[:K])"),
    ],
    "Math": [
        ("Divisibility", "n", (1, 5000), 1, "Next Multiple of K",
         "Given n, print the smallest multiple of K that is greater than or equal to n.",
         N + "while n % K != 0:\n    n += 1\nreturn n"),
        ("Powers", "n", (0, 20), 1, "Raise to the Power K",
         "Given n, print n raised to the power K.",
         N + "result = 1\nfor _ in range(0, K):\n    result *= n\nreturn result"),
        ("Number Bases", "n", (0, 9999), 2, "Convert to Base K",
         "Given a non-negative integer n, print it in base K (digits 0-9, then a, b).",
         N + 'digits = "0123456789abcdef"\nif n == 0:\n    return "0"\nout = ""\nwhile n > 0:\n'
         "    out = digits[n % K] + out\n    n //= K\nreturn out"),
        ("Modular Arithmetic", "ab", (1, 200), 2, "Power Modulo K",
         "Given a and b, print a to the power b, modulo K.",
         "a, b = int(data[0]), int(data[1])\nreturn pow(a, b, K)"),
    ],
    "Sorting": [
        ("Basic Sorting", "nums", (1, 99), 1, "Find the K Smallest Numbers",
         "Given a list of integers, print the K smallest in increasing order.",
         NUMS + "nums.sort()\n" + JOIN % "nums[:K]"),
        ("Custom Order", "nums", (1, 99), 2, "Sort by Remainder Modulo K",
         "Sort the integers by their remainder modulo K, then by value, and print them.",
         NUMS + "nums.sort(key=lambda x: (x % K, x))\n" + JOIN % "nums"),
        ("Selection", "nums", (1, 99), 2, "Find the Number at Rank K",
         "Rank the integers from largest to smallest and print the one at rank K.",
         NUMS + "nums.sort(reverse=True)\nreturn nums[K - 1]"),
        ("Sorting by Distance", "nums", (1, 40), 2, "Sort by Distance from K",
         "Sort the integers by distance from K, then by value, and print them.",
         NUMS + "nums.sort(key=lambda x: (abs(x - K), x))\n" + JOIN % "nums"),
    ],
    "Recursion": [
        ("Factorials", "n", (1, 25), 2, "Factorial in Steps of K",
         "Given n, print n * (n - K) * (n - 2K) and so on while the factor is positive.",
         N + "def fact(x):\n    if x <= 0:\n        return 1\n    return x * fact(x - K)\nreturn fact(n)"),
        ("Sequences", "n", (0, 80), 2, "Fibonacci Modulo K",
         "Given n, print the nth Fibonacci number modulo K, where F(0) = 0 and F(1) = 1.",
         N + "a, b = 0, 1\nfor _ in range(0, n):\n    a, b = b, a + b\nreturn a % K"),
        ("Digit Recursion", "n", (1, 99999), 1, "Digit Sum after Multiplying by K",
         "Given n, multiply it by K and print the sum of the digits of the result.",
         N + "def digit_sum(x):\n    if x < 10:\n        return x\n    return x % 10 + digit_sum(x // 10)\n"
         "return digit_sum(n * K)"),
        ("Combinations", "n", (5, 30), 3, "Choose K Items from N",
         "Given n, print the number of ways to choose K items out of n.",
         N + "result = 1\nfor i in range(0, K):\n    result = result * (n - i) // (i + 1)\nreturn result"),
    ],
    "Dynamic Programming": [
        ("Climbing Stairs", "n", (1, 30), 3, "Climb Stairs up to K at a Time",
         "Given n stairs, print the number of ways to climb them taking 1 to K stairs at a time.",
         N + "ways = [1] + [0] * n\nfor i in range(1, n + 1):\n    for step in range(1, K + 1):\n"
         "        if step <= i:\n            ways[i] += ways[i - step]\nreturn ways[n]"),
        ("Coin Change", "n", (1, 120), 3, "Fewest Coins with a K Coin",
         "Using coins of value 1, K and K + 3, print the fewest coins that make the amount n.",
         N + "coins = [1, K, K + 3]\nbest = [0] + [n] * n\nfor i in range(1, n + 1):\n"
         "    best[i] = 1 + min(best[i - c] for c in coins if c <= i)\nreturn best[n]"),
        ("Subset Sums", "nums", (1, 9), 3, "Count Subsets with Sum K",
         "Given a list of positive integers, print how many subsets add up to exactly K.",
         NUMS + "ways = [1] + [0] * K\nfor x in nums:\n    for total in range(K, x - 1, -1):\n"
         "        ways[total] += ways[total - x]\nreturn ways[K]"),
        ("Optimal Selection", "nums", (1, 50), 3, "Best Sum with a Gap of K",
         "Pick values with at least K unpicked values between any two, and print the largest sum.",
         NUMS + "best = [0]\nfor i, x in enumerate(nums):\n    before = best[max(0, i - K)]\n"
         "    best.append(max(best[-1], x + before))\nreturn best[-1]"),
    ],
    "Data Structures": [
        ("Stacks", "digits", (14, 20), 3, "Remove K Digits",
         "Given a long number, remove K digits so that the remaining number is as small as possible.",
         's, left = data[0], K\nstack = []\nfor c in s:\n    while left > 0 and stack and stack[-1] > c:\n'
         '        stack.pop()\n        left -= 1\n    stack.append(c)\n'
         'if left > 0:\n    stack = stack[:-left]\nreturn "".join(stack).lstrip("0") or "0"'),
        ("Queues", "n", (1, 60), 2, "Last Person in a Circle of Step K",
         "n people stand in a circle and every Kth one leaves. Print the number of the last person.",
         N + "from collections import deque\nq = deque(range(1, n + 1))\nwhile len(q) > 1:\n"
         "    q.rotate(-(K - 1))\n    q.popleft()\nreturn q[0]"),
        ("Hash Maps", "nums", (1, 30), 2, "Values with a Partner K Away",
         "Print how many distinct values x in the list also have x + K in the list.",
         NUMS + "seen = set(nums)\nreturn sum(1 for x in seen if x + K in seen)"),
        ("Heaps", "nums", (1, 99), 3, "Halve the Largest K Times",
         "K times in a row, replace the largest value by half of it (rounded down). Print the final sum.",
         NUMS + "import heapq\nheap = [-x for x in nums]\nheapq.heapify(heap)\nfor _ in range(0, K):\n"
         "    top = -heapq.heappop(heap)\n    heapq.heappush(heap, -(top // 2))\nreturn -sum(heap)"),
    ],
    "Bit Manipulation": [
        ("Shifts", "n", (0, 2000), 1, "Shift Left by K Bits",
         "Given n, print its value after shifting it left by K bits.",
         N + "return n << K"),
        ("Bit Masks", "n", (0, 8191), 2, "Switch On Bit K",
         "Given n, set bit K to 1 (bit 0 is the lowest) and print the result.",
         N + "return n | (1 << K)"),
        ("XOR", "nums", (1, 255), 2, "XOR of a List with K",
         "Print the XOR of all the integers in the list and the number K.",
         "result = K\nfor x in data:\n    result ^= int(x)\nreturn result"),
        ("Bit Counting", "n", (0, 9999), 1, "Count Set Bits after Adding K",
         "Given n, print the number of 1 bits in the binary form of n + K.",
         N + 'return bin(n + K).count("1")'),
    ],
    "Number Theory": [
        ("Common Divisors", "n", (1, 5000), 1, "Greatest Common Divisor with K",
         "Given n, print the greatest common divisor of n and K.",
         N + "a, b = n, K\nwhile b > 0:\n    a, b = b, a % b\nreturn a"),
        ("Primes", "n", (15, 400), 2, "Count Primes Greater than K",
         "Given n, print how many prime numbers are greater than K and at most n.",
         N + "def is_prime(x):\n    if x < 2:\n        return False\n    d = 2\n    while d * d <= x:\n"
         "        if x % d == 0:\n            return False\n        d += 1\n    return True\n"
         "return sum(1 for x in range(K + 1, n + 1) if is_prime(x))"),
        ("Divisors", "n", (1, 5000), 1, "Count Divisors up to K",
         "Given n, print how many of the numbers from 1 to K divide n exactly.",
         N + "return sum(1 for d in range(1, K + 1) if n % d == 0)"),
        ("Remainders", "n", (1, 999), 1, "Count Numbers Leaving 1 Modulo K",
         "Given n, print how many numbers from 1 to n leave remainder 1 when divided by K.",
         N + "return sum(1 for x in range(1, n + 1) if x % K == 1)"),
    ],
}

# Typical mistakes. A mutated solution is kept only if it still passes one or
# two of the three tests, because the app never saves a zero-pass submission.
MUTATIONS = [
    ("n + 1", "n"), ("K + 1", "K"), ("range(1, ", "range(2, "), ("range(0, ", "range(1, "),
    (" > ", " >= "), (" <= ", " < "), (" < ", " <= "), ("== 0", "!= 0"), ("== 1", "== 0"),
    ("reverse=True", "reverse=False"), ("[::-1]", ""), ("K - 1", "K"), ("% 26", "% 25"),
    ("i - K", "i - K + 1"), ("max(", "min("), ("a + b", "a + b + 1"), (" % 10", " % 9"),
    ("[:K]", "[:K + 1]"), ("| (1 << K)", "+ (1 << K)"), ("K", "(K + 1)"), ("K", "(K - 1)"),
    ('.lstrip("0")', ""), ("nums.sort()", "pass"), (", x))", ", -x))"), ("//", "// 1 //"),
]
