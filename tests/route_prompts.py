"""Domande di prova dello smistamento (docs/gold-engine.md, §4), scritte PRIMA delle regole di
gold/route.py e non usate per tararle. Ramo atteso: "code" (scrivere, correggere, velocizzare
codice, o domanda con esempi) oppure "text" (spiegare, conoscenza, confronti).
"""

CASES = [
    ("gold write a function that returns the second largest number in a list", "code"),
    ("gold what's the difference between a list and a tuple?", "text"),
    ("gold why is this slow? can you make it faster?\n```python\ndef f(xs):\n"
     "    return [x for x in xs if xs.count(x) == 1]\n```", "code"),
    ("gold explain this regex: ^(\\d{3})-(\\d{4})$", "text"),
    ("gold fix this, i get TypeError: unsupported operand\n```python\ndef total(items):\n"
     "    return sum(i['price'] for i in items) + ' EUR'\n```", "code"),
    ("gold convert this loop to a list comprehension\n```python\nout = []\nfor x in xs:\n"
     "    if x % 2:\n        out.append(x * x)\n```", "code"),
    ("gold what does yield do in python?", "text"),
    ("gold implement an LRU cache class with get and put in O(1)", "code"),
    ("gold which is faster for membership tests, a set or a list?", "text"),
    ("Given an array of integers, return the length of the longest strictly increasing "
     "subsequence.\nExample 1:\nInput: nums = [10,9,2,5,3,7,101,18]\nOutput: 4", "code"),
]
