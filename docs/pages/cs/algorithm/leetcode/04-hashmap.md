# 哈希表

## [1. 两数之和](https://leetcode.cn/problems/two-sum)

难度: 🟢 Easy ⭐

给定一个整数数组 `nums` 和一个整数目标值 `target`，请你在该数组中找出 **和为目标值** _`target`_ 的那 **两个** 整数，并返回它们的数组下标。

你可以假设每种输入只会对应一个答案，并且你不能使用两次相同的元素。

你可以按任意顺序返回答案。

**示例 1：**

> **输入：** nums = [2,7,11,15], target = 9  
> **输出：** [0,1]  
> **解释：** 因为 nums[0] + nums[1] == 9 ，返回 [0, 1] 。  

**示例 2：**

> **输入：** nums = [3,2,4], target = 6  
> **输出：** [1,2]  

**示例 3：**

> **输入：** nums = [3,3], target = 6  
> **输出：** [0,1]  

**提示：**

- `2 <= nums.length <= 10⁴`
- `-10⁹ <= nums[i] <= 10⁹`
- `-10⁹ <= target <= 10⁹`
- **只会存在一个有效答案**

**进阶：**你可以想出一个时间复杂度小于 `O(n²)` 的算法吗？

**解法一** 哈希表

哈希表，key 是 taget - num[i]，value 是下标。遍历数组过程中，如果发现当前元素在哈希表中有值，即说明有答案。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表</summary>

```java
class Solution {
    public int[] twoSum(int[] nums, int target) {
        Map<Integer, Integer> map = new HashMap<>();
        for (int i = 0; i < nums.length; i++) {
            if (map.containsKey(nums[i])) {
                return new int[] {i, map.get(nums[i])};
            } else {
                map.put(target - nums[i], i);
            }
        }
        return new int[] {-1, -1};
    }
}
```

</details>

**解法二** 排序 + 双指针

对数组排序，双指针分别指向数组首尾，如果两数之和比 target 小，将左指针右移尝试获取更大的值，反之右指针左移。由于题目要求返回序号，所以需要将数组拷贝。

时间复杂度：O($n \log n$)  
空间复杂度：O($n$)  

<details>
<summary>排序 + 双指针</summary>

```java
class Solution {
    public int[] twoSum(int[] nums, int target) {
        int[][] array = new int[nums.length][2];
        for (int i = 0; i < nums.length; i++) {
            array[i] = new int[] {nums[i], i};
        }
        Arrays.sort(array, (int[] e1, int[] e2) -> Integer.compare(e1[0], e2[0]));

        int left = 0;
        int right = array.length - 1;
        while (left < right) {
            int sum = array[left][0] + array[right][0];
            if (sum == target) {
                return new int[] {array[left][1], array[right][1]};
            } else if (sum < target) {
                left++;
            } else {
                right--;
            }
        }
        return null;
    }
}
```

</details>

**解法二** 暴力枚举

直接两层循环枚举两个数，看和是否和 target 相等。

时间复杂度：O($n^2$)  
空间复杂度：O($1$)  

<details>
<summary>暴力</summary>

```java
class Solution {
    public int[] twoSum(int[] nums, int target) {
        for (int i = 0; i < nums.length; i++) {
            for (int j = i + 1; j < nums.length; j++) {
                if (nums[i] + nums[j] == target) {
                    return new int[]{i, j};
                }
            }
        }
        return null;
    }
}
```

</details>
---

## [49.字母异位词分组](https://leetcode.cn/problems/group-anagrams)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个字符串数组，请你将 字母异位词 组合在一起。可以按任意顺序返回结果列表。**字母异位词** 是由重新排列源单词的所有字母得到的一个新单词。

**示例 1:**

> 输入: strs = ["eat", "tea", "tan", "ate", "nat", "bat"]  
> 输出: [["bat"],["nat","tan"],["ate","eat","tea"]]  

**解法一** 哈希表  

使用哈希表，key 是重排序的后的单词，值是字母异位词分组的 List。计算 Key 时把字符串转成字符数组，排序后重新变成字符串。

时间复杂度：O($nk \log k$)  
空间复杂度：O($nk$)

<details>
<summary>哈希表</summary>

```java
class Solution {
    public List<List<String>> groupAnagrams(String[] strs) {
        Map<String, List<String>> result = new HashMap<>();
        for (String str: strs) {
            String key = getKey(str);
            if (result.containsKey(key)) {
                result.get(key).add(str);
            } else {
                List<String> arr = new ArrayList<>();
                arr.add(str);
                result.put(key, arr);
            }
        }
        return new ArrayList<>(result.values());
    }

    private String getKey(String str) {
        char[] ch = str.toCharArray();
        Arrays.sort(ch);
        return new String(ch);
    }
}
```

</details>
---

## [128. 最长连续序列](https://leetcode.cn/problems/longest-consecutive-sequence)

难度: 🟡 Medium ⭐⭐

给定一个未排序的整数数组 nums ，找出数字连续的最长序列（不要求序列元素在原数组中连续）的长度。

**示例 1：**

> 输入：nums = [100,4,200,1,3,2]  
> 输出：4  
> 解释：最长数字连续序列是 [1, 2, 3, 4]。它的长度为 4。  

**示例 2：**

> 输入：nums = [0,3,7,2,5,8,4,6,0,1]  
> 输出：9  

**示例 3：**

> 输入：nums = [1,0,1,2]  
> 输出：3  

**提示：**

- 0 <= nums.length <= 10<sup>5</sup>
- -10<sup>9</sup> <= nums[i] <= 10<sup>9</sup>

**方法一**：哈希表

使用哈希表实现重复元素滤重，遍历哈希表，当值 n+1 也在哈希表中时，说明是连续的，开始循环，直到找到不在哈希表中的元素，即找到一个连续序列。

_注意_  

- 遍历的是哈希表，不要遍历原数组，否则当原数组中存在大量重复元素时会超时。
- 内层循环开始计算长度时，先判断一下是否是连续序列的第一个元素，否则会存在大量的重复循环，比如 1..10000，如果不加这个判断，会多出来9999次无用的判断。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表去重</summary>

```java
class Solution {

    public int longestConsecutive(int[] nums) {
        if (nums == null || nums.length == 0) {
            return 0;
        }
        // 先去重
        Set<Integer> set = new HashSet<>();
        for (int i = 0; i < nums.length; i++) {
            set.add(nums[i]);
        }
        int max = 1;
        for (Integer num : set) {
            // 不连续，从最小开始往上数
            if (!set.contains(num - 1)) { // 连续序列的第一个元素才计数
                int curMax = 1;
                int it = num;
                while (set.contains(it + 1)) {
                    curMax++;
                    it++;
                }
                max = Math.max(max, curMax);
            }
        }
        return max;
    }
}
```

</details>

**方法二**：排序

对数组排序，循环记录当次连续的长度。注意当相邻元素相等时，不计长度。可以用两个指针，也可以用哈希表去重。

用哈希表时：

时间复杂度：O($n \log n$)  
空间复杂度：O($n$)  

<details>
<summary>排序 + 哈希表</summary>

```java
class Solution {
    public int longestConsecutive(int[] nums) {
        int max = 0;
        Set<Integer> set = new HashSet<>();
        Arrays.sort(nums);
        int curMax = 1;
        for (int n: nums) {
            if (!set.contains(n - 1)) {
                curMax = 1;
            } else if (!set.contains(n)){
                curMax++;
            }
            max = Math.max(curMax, max);
            set.add(n);
        }
        return max;
    }
}

```

</details>

用双指针时(耗时最短的解法)：

时间复杂度：O($n \log n$)  
空间复杂度：O($1$)  

<details>
<summary>排序 + 双指针</summary>

```java
class Solution {
    public int longestConsecutive(int[] nums) {
        if (nums.length < 2) {
            return nums.length;
        }
        Arrays.sort(nums);
        int max = 1;
        int length = 1;
        for (int i = 1; i < nums.length; i++) {
            if (nums[i] == nums[i - 1]) {
                continue;
            } else if (nums[i] == nums[i - 1] + 1) {
                length++;
            } else {
                max = Math.max(max, length);
                length = 1;
            }
        }
        return Math.max(max, length);
    }
}
```

</details>
---

## [202. 快乐数](https://leetcode.cn/problems/happy-number)

难度: 🟢 Easy ⭐⭐

编写一个算法来判断一个数 `n` 是不是快乐数。

「快乐数」 定义为：

- 对于一个正整数，每一次将该数替换为它每个位置上的数字的平方和。
- 然后重复这个过程直到这个数变为 1，也可能是 无限循环 但始终变不到 1。
- 如果这个过程 结果为 1，那么这个数就是快乐数。

如果 `n` 是 **快乐数** 就返回 `true` ；不是，则返回 `false` 。

**示例 1：**

> 输入：n = 19  
> 输出：true  
> 解释：  
> 1<sup>2</sup> + 9<sup>2</sup> = 82  
> 8<sup>2</sup> + 2<sup>2</sup> = 68  
> 6<sup>2</sup> + 8<sup>2</sup> = 100  
> 1<sup>2</sup> + 0<sup>2</sup> + 0<sup>2</sup> = 1  

**示例 2：**

> 输入：n = 2  
> 输出：false  

**提示：**

- 1 <= n <= 2<sup>31</sup> - 1

**解法一** 哈希表

计算每个每个位数上平方和，存在哈希表中，下次遍历如果哈希表中存在元素，说明有环不是快乐数。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表</summary>

```java
class Solution {
    public boolean isHappy(int n) {
        Set<Integer> set = new HashSet<>();

        while (true) {
            if (n == 1) {
                return true;
            }
            if (set.contains(n)) {
                return false;
            }
            set.add(n);
            int value = next(n);
            n = value;
        }
    }

     private int next(int n) {
        int next = 0;
        while (n > 0) {
            int d = n % 10;
            n = n / 10;
            next += d * d;
        }
        return next;
    }
}
```

</details>

**解法二** 快慢指针（Floyd 判圈法）

和判断链表是否成环思路一样，计算每个位数的平方和，慢指针每次只算一次，快指针算两次，当快慢指针相等了，说明有环。比方法一更省内存。

时间复杂度：O($\log n$)  
空间复杂度：O($1$)  

<details>
<summary>快慢指针</summary>

```java
class Solution {
    public boolean isHappy(int n) {
        int slow = n;
        int fast = n;
        while (true) {
            int next = next(fast);
            if (fast == 1 || next == 1) {
                return true;
            }
            slow = next(slow);
            fast = next(next);
            if (slow == fast) {
                return false;
            }
        }
    }

    private int next(int n) {
        int next = 0;
        while (n > 0) {
            int d = n % 10;
            n = n / 10;
            next += d * d;
        }
        return next;
    }
}
```

</details>

---

## [205. 同构字符串](https://leetcode.cn/problems/isomorphic-strings)

难度: 🟢 Easy ⭐⭐⭐

给定两个字符串 `s` 和 `t` ，判断它们是否是同构的。

如果 `s` 中的字符可以按某种映射关系替换得到 `t` ，那么这两个字符串是同构的。

每个出现的字符都应当映射到另一个字符，同时不改变字符的顺序。不同字符不能映射到同一个字符上，相同字符只能映射到同一个字符上，字符可以映射到自己本身。

**示例 1：**

> **输入：** s = "egg", t = "add"  
> **输出：** true  
> **解释：**  
> 字符串 `s` 和 `t` 可以通过以下方式变得相同：  
>
> - 将 `'e'` 映射为 `'a'`。  
> - 将 `'g'` 映射为 `'d'`。  

**示例 2：**

> **输入：** s = "f11", t = "b23"  
> **输出：** false  
> **解释：**  
> 字符串 `s` 和 `t` 无法变得相同，因为 `'1'` 需要同时映射到 `'2'` 和 `'3'`。  

**示例 3：**

> **输入：** s = "paper", t = "title"  
> **输出：** true  

**提示：**

- `1 <= s.length <= 5 * 10⁴`
- `t.length == s.length`
- `s` 和 `t` 由任意有效的 ASCII 字符组成

**解法一** 哈希表  

使用两个个 Hash 表分别存 s->t 和 t-s 的映射，遍历检查正反是否都能映射上。遍历过程中，发现有字符的映射关系变了，就说明字符不是一一映射的，即非同构。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表</summary>

```java
class Solution {
    public boolean isIsomorphic(String s, String t) {
        if (s.length() != t.length()) {
            return false;
        }
        Map<Character, Character> s2t = new HashMap<>();
        Map<Character, Character> t2s = new HashMap<>();
        for (int i = 0; i < s.length(); i++) {
            char sc = s.charAt(i);
            char tc = t.charAt(i);
            if ((s2t.containsKey(sc) && s2t.get(sc) != tc)) {
                return false;
            }
            if (t2s.containsKey(tc) && t2s.get(tc) != sc) {
                return false;
            }
            s2t.put(sc, tc);
            t2s.put(tc, sc);
        }

        return true;
    }
}
```

</details>

**解法二** 数组映射

使用哈希表有字符的拆箱和装箱，题目中约定字符串中的字符都是 ASCII 码表中的字符，可以用一个长度 128 的 int[] 来记录每个字符最后一次出现的位置，纵向扫描字符串，对于位置 i 处的字符，如果发现它们映射的位置不一样，说明不是一一映射，即非同构。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>数组映射</summary>

```java
class Solution {
    public boolean isIsomorphic(String s, String t) {
        int[] s2t = new int[128];
        int[] t2s = new int[128];
        // 初始值0，映射值存 i+1（避免和初始0冲突）
        
        for (int i = 0; i < s.length(); i++) {
            char a = s.charAt(i);
            char b = t.charAt(i);
            
            if (s2t[a] != t2s[b]) {
                return false;
            }
            s2t[a] = i + 1;
            t2s[b] = i + 1;
        }
        return true;
    }
}
```

</details>
---

## [219. 存在重复元素 II](https://leetcode.cn/problems/contains-duplicate-ii)

难度: 🟢 Easy ⭐

给你一个整数数组 `nums` 和一个整数 `k` ，判断数组中是否存在两个 **不同的索引** __`i` 和__`j` ，满足 `nums[i] == nums[j]` 且 `abs(i - j) <= k` 。如果存在，返回 `true` ；否则，返回 `false` 。

**示例 1：**

> **输入：** nums = [1,2,3,1], k__ = 3  
> **输出：** true  

**示例 2：**

> **输入：** nums = [1,0,1,1], k__ =__ 1  
> **输出：** true  

**示例 3：**

> **输入：** nums = [1,2,3,1,2,3], k__ =__ 2  
> **输出：** false  

**提示：**

- `1 <= nums.length <= 10⁵`
- `-10⁹ <= nums[i] <= 10⁹`
- `0 <= k <= 10⁵`

**解法一** 哈希表

哈希表存 `<nums[i], i>`，遍历过程中，如果发现存在 key 为 `nums[i]` 的元素，检查 `i - j <= k`，如果不满足条件，可以直接将哈希表中的值更新成 i。因为 i 一直往右走，如果 i 都不满足 i - j <= k，那 i 右边的元素更不可能满足，所以 j 就无需判断了，直接用 i 覆盖。

*小技巧*： Java 中 `Map.put(int,int)` 直接返回被覆盖的值，能少一步 map.containsKey的判断。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表</summary>

```java
class Solution {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        Map<Integer, Integer> num2Index = new HashMap<>();
        for (int i = 0; i < nums.length; i++) {
            Integer j = num2Index.put(nums[i], i);
            if (j != null && i - j <= k) {
                return true;
            }

        }
        return false;
    }
}
```

</details>

**解法二** 滑动窗口 + 哈希表

用 Set 存窗口中的元素，滑动窗口移动过程中，如果长度足够的，先移除窗口最左侧的元素。如果将要添加的元素在窗口中，就直接返回。

时间复杂度：O($n$)  
空间复杂度：O($k$)  

<details>
<summary>滑动窗口 + 哈希表</summary>

```java
class Solution {
    public boolean containsNearbyDuplicate(int[] nums, int k) {
        Set<Integer> set = new HashSet<>(k);

        for (int i = 0; i < nums.length; i++) {
            if (i > k) {
                set.remove(nums[i - k - 1]);
            }
            if (!set.add(nums[i])) {
                return true;
            }
        }
        return false;

    }
}
```

</details>
---

## [242. 有效的字母异位词](https://leetcode.cn/problems/valid-anagram)

难度: 🟢 Easy ⭐️

给定两个字符串 `s` 和 `t` ，编写一个函数来判断 `t` 是否是 `s` 的 字母异位词。字母异位词是通过重新排列不同单词或短语的字母而形成的单词或短语，并使用所有原字母一次。

**示例 1:**

> 输入: s = "anagram", t = "nagaram"  
> 输出: true  

**示例 2:**

> 输入: s = "rat", t = "car"  
> 输出: false  

**提示:**

- 1 <= s.length, t.length <= 5 * 10<sup>4</sup>
- s 和 t 仅包含小写字母

进阶: 如果输入字符串包含 unicode 字符怎么办？你能否调整你的解法来应对这种情况？

**解法一** 哈希表  

使用哈希表，key是字符，value是字符出现的次数。2次遍历，第一次向哈希表中插值，第二次从哈希表中删值。哈表表如果被清空，说明字符串是字母异位词。由于题目中只包含小写字母，可以用 `int[26]` 来当哈希表。

如果扩展到 Unicode 字符集，可以用 `HashMap` 存。

时间复杂度：O($n$)  
空间复杂度：O($S$)，S 为字符集的大小

<details>
<summary>哈希表</summary>

```java
class Solution {
    public boolean isAnagram(String s, String t) {
        if (s.length() != t.length()) {
            return false;
        }
        int[] map = new int[26];
        for (char c: s.toCharArray()) {
            map[c - 'a']++;
        }
        for (char c: t.toCharArray()) {
            map[c - 'a']--;
            if (map[c - 'a'] < 0) {
                return false;
            }
        }
        return true;
    }
}
```

</details>

**解法二** 排序

先对字符串排序，按序排的字符一样，说明字符串是字母异位词。

时间复杂度：O($n \log n$)  
空间复杂度：O($n$)  

<details>
<summary>排序</summary>

```java
class Solution {
    public boolean isAnagram(String s, String t) {
        if (s.length() != t.length()) return false;
        char[] ss = s.toCharArray();
        char[] tt = t.toCharArray();
        Arrays.sort(ss);
        Arrays.sort(tt);
        for (int i = 0; i < ss.length; i++) {
            if (ss[i] != tt[i]) {
                return false;
            }
        }
        return true;
    }
}
```

</details>
---

## [290. 单词规律](https://leetcode.cn/problems/word-pattern)

难度: 🟢 Easy ⭐️

给定一种规律 `pattern` 和一个字符串 `s` ，判断 `s` 是否遵循相同的规律。  
这里的 “遵循” 指完全匹配，例如， `pattern` 里的每个字母和字符串 `s` 中的每个非空单词之间存在着双向连接的对应规律。

具体来说：

- pattern 中的每个字母都 恰好 映射到 s 中的一个唯一单词。
- s 中的每个唯一单词都 恰好 映射到 pattern 中的一个字母。
- 没有两个字母映射到同一个单词，也没有两个单词映射到同一个字母。

**示例1:**

> 输入: pattern = "abba", s = "dog cat cat dog"  
> 输出: true  

**示例 2:**

> 输入:pattern = "abba", s = "dog cat cat fish"  
> 输出: false  

**示例 3:**

> 输入: pattern = "aaaa", s = "dog cat cat dog"  
> 输出: false  

**提示:**

- 1 <= pattern.length <= 300
- pattern 只包含小写英文字母
- 1 <= s.length <= 3000
- s 只包含小写英文字母和 ' '
- s 不包含 任何前导或尾随对空格
- s 中每个单词都被 单个空格 分隔

**解法一** 哈希表  

和同构字符串的解法一样，也是用两个哈希表建立双向映射。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表</summary>

```java
class Solution {
    public boolean wordPattern(String pattern, String s) {
        String[] words = s.split(" ");
        if (pattern.length() != words.length) {
            return false;
        }
        Map<Character, String> dict = new HashMap<>();
        Map<String, Character> dictReverse = new HashMap<>();
        for (int i = 0; i < pattern.length(); i++) {
            char c = pattern.charAt(i);
            String word = words[i];
            if (dict.containsKey(c) && !dict.get(c).equals(word)) {
                return false;
            } 
            if (dictReverse.containsKey(word) && dictReverse.get(word) != c) {
                return false;
            }
            dict.put(c, word);
            dictReverse.put(word, c);
        }
        return true;
    }
}
```

</details>
