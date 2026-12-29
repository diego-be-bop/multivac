"""Misura (c) dell'estrattore (docs/gold-engine.md, §5.1): domande incollate nello stile di
LeetCode, scritte dopo l'estrattore ma NON usate per tararlo (il risultato si riporta com'è).
Testi originali, scritti per la prova; formati: due righe, una riga, true/false, stringhe con
virgole, liste annidate, argomenti senza nome, float, spiegazioni tra un esempio e l'altro.

Ogni voce: (prompt, ARG_NAMES attesi, [(args, atteso), ...]).
"""

CASES = [
    ("""gold solve this
Given an integer array nums and an integer k, return the number of contiguous subarrays whose sum equals k.

Example 1:

Input: nums = [1,1,1], k = 2
Output: 2

Example 2:

Input: nums = [1,2,3], k = 3
Output: 2

Constraints:
1 <= nums.length <= 2 * 10^4""",
     ["nums", "k"], [(([1, 1, 1], 2), 2), (([1, 2, 3], 3), 2)]),

    ("""Given a string s, return true if it is a palindrome after removing all non-alphanumeric characters and ignoring case.
Example 1: Input: s = "A man, a plan, a canal: Panama" Output: true
Example 2: Input: s = "race a car" Output: false""",
     ["s"], [(("A man, a plan, a canal: Panama",), True), (("race a car",), False)]),

    ("""gold could you do this one?
You are given an m x n grid where 1 is land and 0 is water. Return the number of islands.

Example 1:
Input: grid = [["1","1","0"],["0","1","0"],["0","0","1"]]
Output: 2
Explanation: the top-left group and the single cell at the bottom right.""",
     ["grid"], [(([["1", "1", "0"], ["0", "1", "0"], ["0", "0", "1"]],), 2)]),

    ("""Return the median of two sorted arrays.

Example 1:
Input: nums1 = [1,3], nums2 = [2]
Output: 2.00000
Explanation: merged array = [1,2,3] and median is 2.

Example 2:
Input: nums1 = [1,2], nums2 = [3,4]
Output: 2.50000""",
     ["nums1", "nums2"], [(([1, 3], [2]), 2.0), (([1, 2], [3, 4]), 2.5)]),

    ("""Given an array of intervals, merge all overlapping intervals.

Example 1:
Input: intervals = [[1,3],[2,6],[8,10],[15,18]]
Output: [[1,6],[8,10],[15,18]]

Example 2:
Input: intervals = [[1,4],[4,5]]
Output: [[1,5]]""",
     ["intervals"], [(([[1, 3], [2, 6], [8, 10], [15, 18]],), [[1, 6], [8, 10], [15, 18]]),
                     (([[1, 4], [4, 5]],), [[1, 5]])]),

    ("""gold Given a list of words and a string pattern, return the words that match the pattern.
Example 1:
Input: words = ["abc","deq","mee","aqq","dkd","ccc"], pattern = "abb"
Output: ["mee","aqq"]""",
     ["words", "pattern"], [((["abc", "deq", "mee", "aqq", "dkd", "ccc"], "abb"), ["mee", "aqq"])]),

    ("""Design a function that returns the k-th largest element.

Example 1:
Input: [3,2,1,5,6,4], 2
Output: 5
Example 2:
Input: [3,2,3,1,2,4,5,5,6], 4
Output: 4""",
     None, [(([3, 2, 1, 5, 6, 4], 2), 5), (([3, 2, 3, 1, 2, 4, 5, 5, 6], 4), 4)]),

    ("""Given the string s = "leetcode", return the first non-repeating character's index, or -1.

Example 1:
Input: s = "leetcode"
Output: 0

Example 2:
Input: s = "aabb"
Output: -1""",
     ["s"], [(("leetcode",), 0), (("aabb",), -1)]),

    ("""gold can you solve: given a binary matrix, return whether there is a path of 0s from the top-left to the bottom-right.

Example 1:
Input: matrix = [[0,1],[0,0]]
Output: true

Example 2:
Input: matrix = [[0,1],[1,0]]
Output: false

Note: you can move only up, down, left or right.""",
     ["matrix"], [(([[0, 1], [0, 0]],), True), (([[0, 1], [1, 0]],), False)]),

    ("""Given n, return all well-formed combinations of n pairs of parentheses, in lexicographic order.

Example 1:
Input: n = 3
Output: ["((()))","(()())","(())()","()(())","()()()"]

Example 2:
Input: n = 1
Output: ["()"]""",
     ["n"], [((3,), ["((()))", "(()())", "(())()", "()(())", "()()()"]), ((1,), ["()"])]),
]
