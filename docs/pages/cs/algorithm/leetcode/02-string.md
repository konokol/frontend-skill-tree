# 数组/字符串

## [3.无重复字符的最长子串](https://leetcode.cn/problems/longest-substring-without-repeating-characters)

难度: 🟡 Medium ⭐️⭐️

给定一个字符串 `s` ，请你找出其中不含有重复字符的 **最长子串** 的长度。

**示例 1:**

> 输入: s = "abcabcbb"  
> 输出: 3  
> 解释: 因为无重复字符的最长子串是 "abc"，所以其长度为 3。注意 "bca" 和 "cab" 也是正确答案。

**示例 2:**

> 输入: s = "bbbbb"  
> 输出: 1  
> 解释: 因为无重复字符的最长子串是 "b"，所以其长度为 1。

**示例 3:**

> 输入: s = "pwwkew"  
> 输出: 3  
> 解释: 因为无重复字符的最长子串是 "wke"，所以其长度为 3。
> 请注意，你的答案必须是 子串 的长度，"pwke" 是一个子序列，不是子串。

*提示：*

- 0 <= s.length <= 10<sup>5</sup>
- s 由英文字母、数字、符号和空格组成

**解法一** 滑动窗口 + 哈希表

使用左右两个指针记录滑动窗口的起始和终止位置，用一个HashSet记录字符是否出现过，出现过，左指针右移直到该字符移动到窗口外，否则右指针一直右移，同时计算最大子串的长度。

时间复杂度：O($n$)  
空间复杂度：O($1$)

<details>
<summary>滑动窗口</summary>

```java
class Solution {

    public int lengthOfLongestSubstring(String s) {
        Set<Character> set = new HashSet<>();
        int max = 0;
        int start = 0;
        int end = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (set.contains(c)) {
                max = Math.max(max, end - start);
                while (set.contains(c)) {
                    set.remove(s.charAt(start++));
                }
                
            }
            set.add(c);
            end++;
        }
        max = Math.max(max, end - start);
        return max;
    }
}
```

</details>

优化版本，记录窗口中每个字符最后一次出现的下标，当遇到相同字符时，直接跳到对应下标处，能减少一定次数的无效比较。

**注意** 遇到重复字符，更新滑动窗口的左值时，要取重复字符和当前窗口的最大值，即更靠右的位置。

举例：ccbbcc，滑动窗口的中的字符串分别是：

c:  [0,0]  
c:  [1,1]  
cb: [1,2]  
b:  [3,3]  
c:  [4,4]，此时 `start` 已经到 4 了，但是 'c' 最后出现的下标是 1，此时 `start` 应该是 4。  
c:  [5,5]  

<details>
<summary>滑动窗口（优化版）</summary>

```java
    public int lengthOfLongestSubstring(String s) {
        Map<Character, Integer> map = new HashMap<>();
        int max = 0;
        int start = 0;
        int end = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (map.containsKey(c)) {
                start = Math.max(map.get(c) + 1, start); // 应该取更右侧的值
            }
            end = i;
            map.put(c, i);
            max = Math.max(max, end - start + 1);
        }
        return max;
    }
```

</details>
---

## [14. 最长公共前缀](https://leetcode.cn/problems/longest-common-prefix)

难度: 🟢 Easy ⭐⭐

编写一个函数来查找字符串数组中的最长公共前缀。

如果不存在公共前缀，返回空字符串 `""`。

**示例 1：**

> **输入：** strs = ["flower","flow","flight"]  
> **输出：** "fl"  

**示例 2：**

> **输入：** strs = ["dog","racecar","car"]  
> **输出：** ""  
> **解释：** 输入不存在公共前缀。  

**提示：**

- `1 <= strs.length <= 200`
- `0 <= strs[i].length <= 200`
- `strs[i]` 如果非空，则仅由小写英文字母组成

**解法一** 纵向扫描

对所有的字符串逐字符扫描，遇到不同的字符或者某个字串结束之后结束。

[1](https://assets.leetcode.cn/solution-static/14/14_fig2.png?x-oss-process=image%2Fformat%2Cwebp)

时间复杂度：O($mn$)  
空间复杂度：O($1$)  

<details>
<summary>纵向扫描</summary>

```java
class Solution {
    public String longestCommonPrefix(String[] strs) {
        String base = strs[0];
        for (int end = 0; end < base.length(); end++) {
            char c = base.charAt(end);
            for (int i = 1; i < strs.length; i++) {
                if (end >= strs[i].length() || strs[i].charAt(end) != c) {
                    return base.substring(0, end);
                }
            }
        }
        return base;
    }
}
```

</details>

**解法二** 横向扫描

将字符串两两互相比较，计算出最长前缀的长度，不断压缩。中间过程如果是 0 了，直接返回空串。

时间复杂度：O($mn$)  
空间复杂度：O($1$)  

<details>
<summary>纵向扫描</summary>

```java
class Solution {
    public String longestCommonPrefix(String[] strs) {
        int length = strs[0].length();
        for (int i = 1; i < strs.length; i++) {
            if (length == 0) {
                return "";
            } else {
                length = commonPrefix(strs[i - 1], strs[i], length);
            }
        }
        return strs[0].substring(0, length);
    }

    private int commonPrefix(String s, String t, int max) {
        if (s.length() > t.length()) {
            return commonPrefix(t, s, max);
        }
        int index = 0;
        max = Math.min(max, s.length());
        while (index < max && s.charAt(index) == t.charAt(index)) {
            index++;
        }
        return index;
    }
}
```

</details>

**解法三** 分治

直接将字符串分成两段，逐步递归比较。

时间复杂度：O($mn \log n$)  
空间复杂度：O($\log n$)  

<details>
<summary>分治</summary>

```java
class Solution {

    public String longestCommonPrefix(String[] strs) {
        int length = longestCommonPrefix(strs, 0, strs.length - 1);
        if (length == 0) {
            return "";
        }
        return strs[0].substring(0, length);
    }

    public int longestCommonPrefix(String[] strs, int start, int end) {
        if (start == end) {
            return strs[start].length();
        }
        int mid = start + (end - start) / 2;
        int left = longestCommonPrefix(strs, start, mid);
        int right = longestCommonPrefix(strs, mid + 1, end);
        return commonPrefix(strs[start], strs[end], Math.min(left, right));
    }

    private int commonPrefix(String s, String t, int max) {
        if (s.length() > t.length()) {
            return commonPrefix(t, s, max);
        }
        int index = 0;
        max = Math.min(max, s.length());
        while (index < max && s.charAt(index) == t.charAt(index)) {
            index++;
        }
        return index;
    }
}
```

</details>

---

## [76. 最小覆盖子串](https://leetcode.cn/problems/minimum-window-substring)

难度: 🔴 Hard ⭐⭐⭐⭐

给定两个字符串 `s` 和 `t`，长度分别是 `m` 和 `n`，返回 s 中的 **最短窗口 子串**，使得该子串包含 `t` 中的每一个字符（**包括重复字符**）。如果没有这样的子串，返回空字符串 `""`。

测试用例保证答案唯一。

**示例 1：**

> **输入：** s = "ADOBECODEBANC", t = "ABC"  
> **输出：** "BANC"  
> **解释：** 最小覆盖子串 "BANC" 包含来自字符串 t 的 'A'、'B' 和 'C'。  

**示例 2：**

> **输入：** s = "a", t = "a"  
> **输出：** "a"  
> **解释：** 整个字符串 s 是最小覆盖子串。  

**示例 3:**

> **输入:** s = "a", t = "aa"  
> **输出:** ""  
> **解释:** t 中两个字符 'a' 均应包含在 s 的子串中，  
> 因此没有符合条件的子字符串，返回空字符串。  

**提示：**

- `m == s.length`
- `n == t.length`
- `1 <= m, n <= 10⁵`
- `s` 和 `t` 由英文字母组成

**进阶：**你能设计一个在 `O(m + n)` 时间内解决此问题的算法吗？

**解法一** 滑动窗口 + 哈希表

使用哈希表保存子串中每个对应字符出现的次数，滑动窗口，记录每个窗口中子串是否满足条件，满足条件移动窗口左值，否则移动窗口右值。

时间复杂度：O($Cm + n$)  
空间复杂度：O($C$) C 是字符集的长度  

<details>
<summary>滑动窗口</summary>

```java
class Solution {
    public String minWindow(String s, String t) {
        if (s.length() < t.length()) {
            return "";
        }
        Map<Character, Integer> dict = new HashMap<>();
        Map<Character, Integer> subDict = new HashMap<>();
        for (int i = 0; i < t.length(); i++) {
            char c = t.charAt(i);
            dict.put(c, dict.getOrDefault(c, 0) + 1);
        }
        int left = 0;
        int right = 0;
        int rl = 0;
        int rr = Integer.MAX_VALUE;
        while (right < s.length()) {
            char rc = s.charAt(right);
            subDict.put(rc, subDict.getOrDefault(rc, 0) + 1);
            while (contains(dict, subDict)) {
                char lc = s.charAt(left);
                subDict.put(lc, subDict.getOrDefault(lc, 1) - 1);
                if (rr - rl > right - left) {
                    rl = left;
                    rr = right;
                }
                left++;
            }
            right++;
        }
        if (rr - rl > s.length()) {
            return "";
        } else {
            return s.substring(rl, rr + 1);
        }
    }

    private boolean contains(Map<Character, Integer> dict, Map<Character, Integer> subDict) {
        for (Map.Entry<Character, Integer> entry : dict.entrySet()) {
            Character c = entry.getKey();
            int count = entry.getValue();
            int subCount = subDict.getOrDefault(c, 0);
            if (count > subCount) {
                return false;
            }
        }
        return true;
    }
}
```

</details>

**解法二** 滑动窗口 + 字符计数

在解法一中，每次滑动窗口一移动，都需要遍历两个哈希表来比较字符集，会有比较多的比较，可以优化成滑动过程中，只比较字符出现的次数。具体思路是：

统计 `t` 中字符出现的词频和种类，记作 `int[] need` 和 `requiredCnt`，在 `s` 中遍历时，记住滑动窗口中的词频，记作 `int[] window`，同时统计滑动窗口中词频已经满足条件的字符数，记作 `formed`。

当 `formed == requiredCnt` 时，说明滑动窗口中的子串已经满足条件了，此时尝试压缩滑动窗口的左边界，使得滑动窗口的长度尽可能短，压缩过程中，更新最小值。

当遍历完之后，记录的最小值就是答案。需要注意的是，有可能没有满足条件的子串，因此需要把最小值的初始值设置成一个比较大的值，如果最终这个值没有变小，说明没有满足条件的值。

时间复杂度：O($m + n$)
空间复杂度：O($C$) C 固定是 128，也可以看做是O($1$)  

<details>
<summary>滑动窗口</summary>

```java
class Solution {
    public String minWindow(String s, String t) {
        int m = s.length();
        int n = t.length();
        if (m < n)
            return "";

        // t 字符字典
        int[] need = new int[128];
        // t 字符个数
        int requiredCnt = 0;
        for (char c : t.toCharArray()) {
            if (need[c] == 0) requiredCnt++;
            need[c]++;
        }

        int start = 0;
        int end = 0;
        // 已满足条件的字符
        int formedCnt = 0;
        // 滑动窗口中的字符数
        int[] window = new int[128];

        int minLength = m + 1;
        int minStart = 0;
        while (end < m) {
            char c = s.charAt(end);
            window[c]++;
            if (need[c] > 0 && window[c] == need[c]) {
                formedCnt++;
            }
            // 满足条件时，尝试压缩，更新最小值
            while (formedCnt == requiredCnt && start <= end) {
                if (end - start + 1 < minLength) {
                    minStart = start;
                    minLength = end - start + 1;
                }
                c = s.charAt(start);
                window[c]--;
                if (need[c] > 0 && window[c] < need[c]) {
                    formedCnt--;
                }
                start++;
            }

            end++;
        }
        return minLength > m ? "" : s.substring(minStart, minStart + minLength);
    }
}

```

</details>
---

## [151. 反转字符串中的单词](https://leetcode.cn/problems/reverse-words-in-a-string)

难度: 🟡 Medium ⭐⭐⭐

给你一个字符串 `s` ，请你反转字符串中 **单词** 的顺序。

**单词** 是由非空格字符组成的字符串。`s` 中使用至少一个空格将字符串中的 **单词** 分隔开。

返回 **单词** 顺序颠倒且 **单词** 之间用单个空格连接的结果字符串。

**注意：**输入字符串 `s`中可能会存在前导空格、尾随空格或者单词间的多个空格。返回的结果字符串中，单词间应当仅用单个空格分隔，且不包含任何额外的空格。

**示例 1：**

> **输入：** s = "the sky is blue"  
> **输出：** "blue is sky the"  

**示例 2：**

> **输入：** s = "  hello world  "  
> **输出：** "world hello"  
> **解释：** 反转后的字符串中不能存在前导空格和尾随空格。  

**示例 3：**

> **输入：** s = "a good   example"  
> **输出：** "example good a"  
> **解释：** 如果两个单词间有多余的空格，反转后的字符串需要将单词间的空格减少到仅有一个。  

**提示：**

- `1 <= s.length <= 10⁴`
- `s` 包含英文大小写字母、数字和空格 `' '`
- `s` 中 **至少存在一个** 单词

**进阶：**如果字符串在你使用的编程语言中是一种可变数据类型，请尝试使用 `O(1)` 额外空间复杂度的 **原地** 解法。

**解法一** 直接调 API

直接调用字符串和集合的 API。

1. 先根据空格分割字符串，将结果放到集合中；
2. 反转集合；
3. 拼接集合中的字符；

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>直接调API</summary>

```java
class Solution {
    
    public String reverseWords(String s) {
        List<String> list = Arrays.asList(s.trim().split("\\s+"));
        Collections.reverse(list);
        return String.join(" ", list);
    }
}
```

</details>

**解法二** 原地反转

先把字符串转换成字符数组，对数组原地操作，没有使用额外的空间

1. 使用快慢指针，去掉数组中多余的空格，返回字符串的长度；
2. 对数组整体反转一次，将反转数组抽出函数，用双指针解决；
3. 遍历字符数组，用快慢指针，遇到空格时，对单词反转；
4. 将字符数组转成字符串。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>原地反转</summary>

```java
class Solution {
    public String reverseWords(String s) {
        char[] chars = s.toCharArray();
        int n = trim(chars);
        reverse(chars, 0, n - 1);

        int start = 0;
        for (int end = 0; end <= n; end++) {
            if (end == n || chars[end] == ' ') {
                reverse(chars, start, end - 1);
                start = end + 1;
            }
        }
        return new String(chars, 0, n);
    }

    // 去除首尾空格和中间多余空格，返回新长度
    private int trim(char[] chars) {
        int slow = 0;
        for (int fast = 0; fast < chars.length; fast++) {
            if (chars[fast] != ' ') {
                // 非空格：单词之间补一个空格（第一个单词前不补）
                if (slow > 0) chars[slow++] = ' ';
                // 复制整个单词
                while (fast < chars.length && chars[fast] != ' ') {
                    chars[slow++] = chars[fast++];
                }
            }
        }
        return slow;
    }

    private void reverse(char[] chars, int left, int right) {
        while (left < right) {
            char temp = chars[left];
            chars[left] = chars[right];
            chars[right] = temp;
            left++;
            right--;
        }
    }
}
```

</details>

**解法三** 栈

遍历字符串，每次拼接非空格的字符，遇到空格入栈，最后将栈拼接一下。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>栈</summary>

```java
class Solution {
    public String reverseWords(String s) {
        Deque<StringBuilder> deque = new LinkedList<>();
        StringBuilder builder = new StringBuilder();
        for (char c : s.toCharArray()) {
            if (c == ' ') {
                if (builder.length() > 0) {
                    deque.push(builder);
                    builder = new StringBuilder();
                }
            } else {
                builder.append(c);
            }
        }
        if (builder.length() > 0) {
            deque.push(builder);
        }
        return String.join(" ", deque);
    }
}
```

</details>

**解法四** 倒序交替扫描

既然是反转，可以直接倒序扫描，找到每个单词的起始和终止位置。调用 StringBuilder 的 append，截取一部分字符串。

注意：append 有两个方法，参数时数组时第三个参数时子串长度，`StringBuilder.append(char[] str, int offset, int len)`。参数是字符串时第三个参数是区间右界(左开右闭)，`StringBuilder.append(String str, int start, int end)`。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>倒序交替扫描</summary>

```java
class Solution {
    public String reverseWords(String s) {
        StringBuilder builder = new StringBuilder();
        int start = 0;
        int end = s.length() - 1;
        char[] strs = s.toCharArray();
        while (end >= 0) {
            while (end >= 0 && strs[end] == ' ') {
                end--;
            }
            if (end < 0) break;

            start = end;
            while (start >= 0 && strs[start] != ' ') {
                start--;
            }
            
            builder.append(strs, start + 1, end - start);
            builder.append(' ');
            end = start;
        }
        if (builder.length() > 0) {
            builder.setLength(builder.length() - 1);
        }
        return builder.toString();
    }
}
```

</details>
---
