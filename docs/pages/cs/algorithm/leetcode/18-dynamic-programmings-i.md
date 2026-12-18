# 动态规划

## [5.最长回文子串](https://leetcode.cn/problems/longest-palindromic-substring/description)

难度: 🟡 Medium ⭐️⭐️⭐️⭐️

给你一个字符串 `s`，找到 `s` 中最长的 **回文** 子串。

示例 1：

输入：`s = "babad"`
输出：`"bab"`
解释：`"aba"` 同样是符合题意的答案。

示例 2：

输入：`s = "cbbd"`
输出：`"bb"`

**解法一** 动态规划

**解法二** 中心扩展算法

遍历到位置i时，向左右两边扩展，回文串分aba和aa两种情况，分别算出两个左右边界，当长度更长时，更新最左和最右值。

<details>
  <summary>中心扩展算法</summary>

 ```java
    public String longestPalindrome(String s) {
         int start = 0;
         int end = 0;
         int max = 0;
         for (int i = 0; i < s.length(); i++) {
            int len = Math.max(find(s, i, i), find(s, i, i + 1));
            if (len > max) {
                start = i - (len - 1) / 2;
                end = i + len / 2;
                max = len;
            }
         }
         return s.substring(start, end + 1);
    }

    private int find(String s, int start, int end) {
        while (start >= 0 && end < s.length() && s.charAt(start) == s.charAt(end)) {
            start--;
            end++;
        }
        return end - start - 1;
    }
  ```

</details>

---

## [32.最长有效括号](https://leetcode.cn/problems/longest-valid-parentheses)

难度: 🔴 Hard ⭐️⭐️⭐️⭐️

给你一个只包含 `'('` 和 `')'` 的字符串，找出最长有效（格式正确且连续）括号子串的长度。

**示例 1：**

> 输入：`s = "(()"`  
> 输出：`2`  
> 解释：最长有效括号子串是 `"()"`  

**示例 2：**

> 输入：`s = ")()())"`  
> 输出：`4`  
> 解释：最长有效括号子串是 `"()()"`  

**示例 3：**

> 输入：`s = "()(())"`  
> 输出：`6`  
> 解释：最长有效括号子串是 `"()(())"`  

提示：

- 0 <= s.length <= 3 * 10<sup>4</sup>
- s[i] 为 '(' 或 ')'

**解法一** 动态规划

使用数组dp[i]表示子串中以i结尾的最长连续括号数，当遍历到位置i时，考虑3种情况，列出状态转移方程：  

1. `s[i] == '('`，必定不连续，`dp[i] = 0`;
2. `s[i] == ')'` 且 `s[i - 1] == '('`，表示 `...()` 的情况，直接加2，`dp[i] = dp[i - 2] + 2`;
3. `s[i] == ')'` 且 `s[i - 1] == ')'`，表示 `...))` 的情况，向前追溯到 `dp[i - 1]` 个位置，子串 `s[i - dp[i - 1], i - 1]`必定是连续有效的括号，只需要判断 `i - dp[i - 1]` 的前一个字符是否为 `(`，是则说明可以多加一对括号，`dp[i] = dp[i - 1] + dp[i - dp[i-1] - 2] + 2`

在2和3中，需注意边界情况，不要越界。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
  <summary>动态规划</summary>

```java
class Solution {
    public int longestValidParentheses(String s) {
        int max = 0;
        int[] dp = new int[s.length()];

        char[] strs = s.toCharArray();
        for (int i = 1; i < s.length(); i++) {
            if (strs[i] == ')') {
                if (strs[i - 1] == '(') {
                    // ...()
                    if (i - 2 >= 0) {
                        dp[i] = dp[i - 2] + 2;
                    } else {
                        dp[i] = 2;
                    }
                    
                } else {
                    // ...))
                    int left = i - dp[i - 1];// (i - 1) - dp[i - 1] + 1;
                    if (left - 1 >= 0 && strs[left - 1] == '(') {
                        if (left - 2 >= 0) {
                            dp[i] = dp[i - 1] + dp[left - 2] + 2;
                        } else {
                            dp[i] = dp[i - 1] + 2;
                        }
                    }
                }
            }
            max = Math.max(max, dp[i]);
        }
        return max;
    }
}
```

</details>

**解法二** 栈

在栈中保存最后一个无法匹配的右括号下标，初始放一个 -1。遍历字符串：

- 遇到 `(`，直接入栈
- 遇到 `)`，先出栈匹配一个 `(`
    - 栈为空，说明当前右括号无法匹配，把当前下标直接入栈；
    - 栈非空，当前有效长度为 `i - stack.peek()`，更新最大长度。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>栈</summary>

```java
class Solution {
    public int longestValidParentheses(String s) {
        int max = 0;
        int cur = 0;
        Deque<Integer> stack = new LinkedList<>();
        stack.push(-1);

        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '(') {
                stack.push(i);
            } else {
                stack.pop();
                if (stack.isEmpty()) {
                    stack.push(i);
                } else {
                    max = Math.max(i - stack.peek(), max);
                }
            }
        }
        return max;
    }
}
```

</details>

**解法三** 贪心（双计数器）

先从左往右扫描，分别记录左右括号的数量，当遇到右括号数量更多时，说明不匹配了，将数量置零，当左右括号的数量一样时，说明正好匹配，更新max的值。再次从右往左遍历，一样的算法，再算一次max。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>双计数器</summary>

```java
class Solution {
    public int longestValidParentheses(String s) {
        int max = 0;
        int left = 0;
        int right = 0;
        for (int i = 0; i < s.length(); i++) {
            if (s.charAt(i) == '(') {
                left++;
            } else {
                right++;
            }
            if (left == right) {
                max = Math.max(max, right * 2);
            } else if (right > left) {
                left = 0;
                right = 0;
            }
        }

        left = 0;
        right = 0;
        for (int i = s.length() - 1; i >= 0; i--) {
            if (s.charAt(i) == '(') {
                left++;
            } else {
                right++;
            }
            if (left == right) {
                max = Math.max(max, left * 2);
            } else if (left > right) {
                left = 0;
                right = 0;
            }
        }
        return max;
    }
}
```

</details>
---

## [53. 最大子数组和](https://leetcode.cn/problems/maximum-subarray)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数数组 nums ，请你找出一个具有最大和的连续子数组（子数组最少包含一个元素），返回其最大和。

子数组是数组中的一个连续部分。

**示例 1：**

> 输入：nums = [-2,1,-3,4,-1,2,1,-5,4]  
> 输出：6
> 解释：连续子数组 [4,-1,2,1] 的和最大，为 6 。

**示例 2：**

> 输入：nums = [1]  
> 输出：1

**示例 3：**

> 输入：nums = [5,4,-1,7,8]  
> 输出：23  

**提示：**

- 1 <= nums.length <= 10<sup>5</sup>
- -10<sup>4</sup> <= nums[i] <= 10<sup>4</sup>

**解法一** 动态规划

定义状态 `int[] dp`，`dp[i]` 表示 以位置 i 结尾的子数组的最大和。遍历到位置 i 时，有两种情况：

- 扩展上一个子数组得到更大的和，则 `dp[i] = dp[i - 1] + nums[i]`
- 扩展上一个子数组造成和更小，则重新开始，`dp[i] = nums[i]`

取上述两种情况的最大值，并在遍历过程中实时更新最大值。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>动态规划</summary>
  
```java
class Solution {
    public int maxSubArray(int[] nums) {
        int[] dp = new int[nums.length];
        dp[0] = nums[0];
        int max = dp[0];
        for (int i = 1; i < nums.length; i++) {
            dp[i] = Math.max(dp[i - 1] + nums[i], nums[i]);
            max = Math.max(dp[i], max);
        }
        return max;
    }
}   
```

</details>

由于 `dp` 只用到了上一个元素，所以也可以只用一个变量保存上一次的结果。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>动态规划</summary>
  
```java
class Solution {
    public int maxSubArray(int[] nums) {
        int max = Integer.MIN_VALUE;
        int pre = 0;
        for (int n: nums) {
            pre = Math.max(pre + n, n);
            max = Math.max(pre, max);
        }
        return max;
    }
} 
```

</details>
---

## [70. 爬楼梯](https://leetcode.cn/problems/climbing-stairs)

难度: 🟢 Easy ⭐️

假设你正在爬楼梯。需要 n 阶你才能到达楼顶。

每次你可以爬 1 或 2 个台阶。你有多少种不同的方法可以爬到楼顶呢？

**解法一** 动态规划

状态转移方程是一个斐波拉契数列，`f(n) = f(n-1) + f(n-2)`，其中 `f(0) = 0`, `f(1) = 1`。

<details>
  <summary>斐波拉契数列</summary>
  
```java
class Solution{

    public int climbStairs(int n) {
        int l1 = 0;
        int l2 = 1;
        int sum = 0;
        for (int i = 0; i < n; i++) {
            sum = l1 + l2;
            l1 = l2;
            l2 = sum;
        }
        return sum;
    }
}
```

</details>

**解法二** 矩阵快速幂

---

## [118.杨辉三角](https://leetcode.cn/problems/pascals-triangle/description)

难度: 🟢 Easy ⭐️

给定一个非负整数 numRows，生成「杨辉三角」的前 numRows 行。

在「杨辉三角」中，每个数是它左上方和右上方的数的和。

![杨辉三角](https://pic.leetcode.cn/1626927345-DZmfxB-PascalTriangleAnimated2.gif)

**解法一** 动态规划

杨辉三角的每一列的元素满足条件`f(n)[i] = f(n - 1)[i] + f(n-1)[i-1]`，根据条件直接循环。

<details>
  <summary>动态规划</summary>

```java
class Solution {
    public List<List<Integer>> generate(int numRows) {
         List<List<Integer>> ans = new ArrayList<>(numRows);
         // f(n)[i] = f(n - 1)[i] + f(n-1)[i-1]
         for (int i = 0; i < numRows; i++) {
            List<Integer> row = new ArrayList<>(i + 1);
            for (int j = 0; j < i + 1; j++) {
                if (j == 0 || j == i) {
                    row.add(1);
                } else {
                    List<Integer> last = ans.get(i - 1);
                    row.add(last.get(j) + last.get(j - 1));
                }
            }
            ans.add(row);
         }
         return ans;
    }
}
```

</details>
---

## [123.买卖股票的最佳时机 III](https://leetcode.cn/problems/best-time-to-buy-and-sell-stock-iii)

难度: 🔴 Hard ⭐️⭐️⭐️⭐️

给定一个数组，它的第 i 个元素是一支给定的股票在第 i 天的价格。

设计一个算法来计算你所能获取的最大利润。你最多可以完成 两笔 交易。

注意：你不能同时参与多笔交易（你必须在再次购买前出售掉之前的股票）。

**示例 1:**

> 输入：prices = [3,3,5,0,0,3,1,4]  
> 输出：6  
> 解释：在第 4 天（股票价格 = 0）的时候买入，在第 6 天（股票价格 = 3）的时候卖出，这笔交易所能获得利润 = 3-0 = 3 。  
> 随后，在第 7 天（股票价格 = 1）的时候买入，在第 8 天 （股票价格 = 4）的时候卖出，这笔交易所能获得利润 = 4-1 = 3 。

**示例 2：**

> 输入：prices = [1,2,3,4,5]  
> 输出：4  
> 解释：在第 1 天（股票价格 = 1）的时候买入，在第 5 天 （股票价格 = 5）的时候卖出, 这笔交易所能获得利润 = 5-1 = 4 。  
> 注意你不能在第 1 天和第 2 天接连购买股票，之后再将它们卖出。  
> 因为这样属于同时参与了多笔交易，你必须在再次购买前出售掉之前的股票。

**示例 3：**

> 输入：prices = [7,6,4,3,1]  
> 输出：0  
> 解释：在这个情况下, 没有交易完成, 所以最大利润为 0。  

**示例 4：**

> 输入：prices = [1]  
> 输出：0  

**提示：**

- 1 <= prices.length <= 10<sup>5</sup>
- 0 <= prices[i] <= 105

**解法一** 动态规划

最多可以交易 2 次，每天结束后，交易的情况有：

- 未操作
- 只买入了一次，前提是之前没交易过
- 完成了一次完整交易，当日卖出，前提是之前只买入了一次
- 买入了两次，前提是完成了一次完整了交易，即买入一次，卖出一次
- 完整完成了两次交易，前提是已经完成一次交易后，又买入了一次

用 5 个变量分别表示这几种状态下，收益的最大值，依次递推。

时间复杂度：O($n$)  
空间复杂度：O($1$)

<details>
<summary>动态规划</summary>

```java
class Solution {
    public int maxProfit(int[] prices) {
        int buy0 = 0; // 未操作
        int buy1 = -prices[0]; // 买入 1 次
        int sell1 = 0; // 卖出 1 次
        int buy2 = -prices[0]; // 买入 2 次
        int sell2 = 0; // 卖出 2 次

        for (int i = 1; i < prices.length; i++) {
            buy1 = Math.max(buy1, buy0 - prices[i]);
            sell1 = Math.max(sell1, buy1 + prices[i]);
            buy2 = Math.max(buy2, sell1 - prices[i]);
            sell2 = Math.max(sell2, buy2 + prices[i]);
        }
        return Math.max(sell1, sell2);
    }
}
```

<details>
---

## [135. 分发糖果](https://leetcode.cn/problems/candy)

难度: 🔴 Hard ⭐⭐⭐⭐

`n` 个孩子站成一排。

给你一个整数数组 `ratings` 表示每个孩子的评分。

你需要按照以下要求，给这些孩子分发糖果：

- 每个孩子 **至少** 分配到 `1` 个糖果。
- 相邻两个孩子中，评分 **更高** 的那个会获得更多的糖果。

请你给每个孩子分发糖果，计算并返回需要准备的 **最少** 糖果数目。

**示例 1：**

> **输入：** ratings = [1,0,2]  
> **输出：** 5  
> **解释：** 你可以分别给第一个、第二个、第三个孩子分发 2、1、2 颗糖果。  

**示例 2：**

> **输入：** ratings = [1,2,2]  
> **输出：** 4  
> **解释：** 你可以分别给第一个、第二个、第三个孩子分发 1、2、1 颗糖果。  
> 第三个孩子只得到 1 颗糖果，这满足题面中的两个条件。  

**提示：**

- `1 <= n == ratings.length <= 5 * 10⁴`
- `0 <= ratings[i] <= 5 * 10⁴`

**解法一** 动态规划

分两趟扫描，分别从左边和从右边扫描，记录每个方向上需要的最大糖果，记作 `int[] left` 和 `int[] right`。从左往右时，如果位置 i 的元素比前一个要大，就多分一个，即在前一个的基础上加一，否则分最少的 1 就行。从右往左时同理。

两趟扫描之后，比较每个位置 i，取 `left[i]` 和 `right[i]` 的最大值，就能同时满足两边。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>动态规划-左右数组</summary>

```java
class Solution {
    public int candy(int[] ratings) {
        int[] left = new int[ratings.length];
        int[] right = new int[ratings.length];
        left[0] = 1;

        for (int i = 1; i < ratings.length; i++) {
            if (ratings[i] > ratings[i - 1]) {
                left[i] = left[i - 1] + 1;
            } else {
                left[i] = 1;
            }
        }

        right[ratings.length - 1] = 1;
        for (int j = ratings.length - 2; j >= 0; j--) {
            if (ratings[j] > ratings[j + 1]) {
                right[j] = right[j + 1] + 1;
            } else {
                right[j] = 1;
            }
        }

        int min = 0;
        for (int i = 0; i < ratings.length; i++) {
            min += Math.max(left[i], right[i]);
        }
        return min;
    }
}
```

</details>
---

## [139.单词拆分](https://leetcode.cn/problems/word-break)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个字符串 `s` 和一个字符串列表 `wordDict` 作为字典。如果可以利用字典中出现的一个或多个单词拼接出 `s` 则返回 `true`。

注意：不要求字典中出现的单词全部都使用，并且字典中的单词可以重复使用。

**示例 1：**

> 输入: s = "leetcode", wordDict = ["leet", "code"]  
> 输出: true  
> 解释: 返回 true 因为 "leetcode" 可以由 "leet" 和 "code" 拼接成。  

**示例 2：**

> 输入: s = "applepenapple", wordDict = ["apple", "pen"]  
> 输出: true  
> 解释: 返回 true 因为 "applepenapple" 可以由 "apple" "pen" "apple" 拼接成。
> 注意，你可以重复使用字典中的单词。

**示例 3：**

> 输入: s = "catsandog", wordDict = ["cats", "dog", "sand", "and", "cat"]  
> 输出: false  

**提示：**

- 1 <= s.length <= 300
- 1 <= wordDict.length <= 1000
- 1 <= wordDict[i].length <= 20
- s 和 wordDict[i] 仅由小写英文字母组成
- wordDict 中的所有字符串 互不相同

**解法一** 动态规划

dp[i] 表示子串 s[0, i] 是否可以满足题设条件。状态转移方程为 `dp[i] = dp[j] + dict.contains(s[j, i])`。

时间复杂度：O($n^2$)  
空间复杂度：O($n$)  

<details>
  <summary>动态规划</summary>

```java
class Solution {
    public boolean wordBreak(String s, List<String> wordDict) {
        // dp[i] = dp[j] && wordDict.contains(s[j, i])
        Set<String> dict = new HashSet<>(wordDict);
        boolean[] dp = new boolean[s.length() + 1];
        dp[0] = true;
        for (int i = 1; i <= s.length(); i++) {
            for (int j = 0; j < i; j++) {
                if (dp[j] && dict.contains(s.substring(j, i))) {
                    dp[i] = true;
                    break;
                }
            }
        }
        return dp[s.length()];
    }
}
```

</details>
---

## [152.乘积最大的子数组](https://leetcode.cn/problems/maximum-product-subarray/description)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数数组 `nums` ，请你找出数组中乘积最大的非空连续 **子数组**（该子数组中至少包含一个数字），并返回该子数组所对应的乘积。

测试用例的答案是一个 **32-位** 整数。

**示例 1:**

> 输入: `nums = [2,3,-2,4]`  
> 输出: `6`  
> 解释: 子数组 `[2,3]` 有最大乘积 `6`。  

**示例 2:**

> 输入: `nums = [-2,0,-1]`  
> 输出: `0`  
> 解释: 结果不能为 `2`, 因为 `[-2,-1]` 不是子数组。  

**提示:**

- 1 <= nums.length <= 2 * 10<sup>4</sup>
- -10 <= nums[i] <= 10
- nums 的任何子数组的乘积都 保证 是一个 **32-位** 整数

**解法一** 动态规划 + 滚动数组

乘积最大的子数组需要考虑负数相乘为正数的情况，max[i]和min[i]分表示以下标i结尾的子数组的最大值和最小值，状态转移方程为：

- `max[i] = max(nums[i], nums[i] * max[i - 1], nums[i] * min[i-1])`
- `min[i] = min(nums[i], nums[i] * max[i - 1], nums[i] * min[i-1])`

由于向后搜索时，由于只需要用到前一个数字，所以只使用2个数字来记录上一步的最大值和最小值，可以节省空间复杂度。

<details>
  <summary>动态规划 + 滚动数组</summary>

```java
class Solution {

      public int maxProduct(int[] nums) {
        int max = nums[0];
        int min = nums[0];
        int ans = nums[0];
        for (int i = 1; i < nums.length; i++) {
            int newMax = Math.max(nums[i], Math.max(max * nums[i], min * nums[i]));
            int newMin = Math.min(nums[i], Math.min(min * nums[i], max * nums[i]));
            max = newMax;
            min = newMin;
            ans = Math.max(max, ans);
        }
        return ans;
    }
}
  ```

</details>
---

## [188.买卖股票的最佳时机 IV](https://leetcode.cn/problems/best-time-to-buy-and-sell-stock-iv)

难度: 🔴 Hard ⭐️⭐️⭐️⭐️

给你一个整数数组 `prices` 和一个整数 `k` ，其中 `prices[i]` 是某支给定的股票在第 `i` 天的价格。

设计一个算法来计算你所能获取的最大利润。你最多可以完成 `k` 笔交易。也就是说，你最多可以买 `k` 次，卖 `k` 次。

注意：你不能同时参与多笔交易（你必须在再次购买前出售掉之前的股票）。  

**示例 1：**

> 输入：k = 2, prices = [2,4,1]  
> 输出：2  
> 解释：在第 1 天 (股票价格 = 2) 的时候买入，在第 2 天 (股票价格 = 4) 的时候卖出，这笔交易所能获得利润 = 4-2 = 2 。  

**示例 2：**

> 输入：k = 2, prices = [3,2,6,5,0,3]  
> 输出：7  
> 解释：在第 2 天 (股票价格 = 2) 的时候买入，在第 3 天 (股票价格 = 6) 的时候卖出, 这笔交易所能获得利润 = 6-2 = 4 。
> 随后，在第 5 天 (股票价格 = 0) 的时候买入，在第 6 天 (股票价格 = 3) 的时候卖出, 这笔交易所能获得利润 = 3-0 = 3 。

**提示：**

- 1 <= k <= 100
- 1 <= prices.length <= 1000
- 0 <= prices[i] <= 1000

**解法一** 动态规划

和交易 2 次的解法类似，只不过将 5 个变量改成数组。每天结束后的交易情况，`buy[i]` 表示恰好完成 i 次买入，`sell[i]` 表示恰好完成 i 次卖出，`buy[i]` 的值可以从上一天递推出来，`sell[i]` 的值可以从当天递推出来。

注意：为了防止值被覆盖，`buy[]` 和 `sell[]` 需要倒序遍历。

时间复杂度：O($nk$)  
空间复杂度：O($k$)  

<details>
<summary>动态规划</summary>

```java
class Solution {
    public int maxProfit(int k, int[] prices) {
        if (prices.length == 0) {
            return 0;
        }
        int[] buy = new int[k + 1];
        int[] sell = new int[k + 1];
        for (int i = 0; i <= k; i++) {
            buy[i] = -prices[0];
            sell[i] = 0;
        }

        for (int i = 1; i < prices.length; i++) {
            for (int j = k; j > 0; j--) {
                buy[j] = Math.max(buy[j], sell[j - 1] - prices[i]);
                sell[j] = Math.max(sell[j], buy[j] + prices[i]);
            }
        }
        return sell[k];
    }
}
```

<details>

---

## [198.打家劫舍](https://leetcode.cn/problems/house-robber)

难度: 🟡 Medium ⭐⭐

你是一个专业的小偷，计划偷窃沿街的房屋。每间房内都藏有一定的现金，影响你偷窃的唯一制约因素就是相邻的房屋装有相互连通的防盗系统，如果两间相邻的房屋在同一晚上被小偷闯入，系统会自动报警。

给定一个代表每个房屋存放金额的非负整数数组，计算你 不触动警报装置的情况下 ，一夜之内能够偷窃到的最高金额。

**示例 1：**

> 输入：[1,2,3,1]  
> 输出：4  
> 解释：偷窃 1 号房屋 (金额 = 1) ，然后偷窃 3 号房屋 (金额 = 3)。
> 偷窃到的最高金额 = 1 + 3 = 4 。

**示例 2：**

> 输入：[2,7,9,3,1]  
> 输出：12  
> 解释：偷窃 1 号房屋 (金额 = 2), 偷窃 3 号房屋 (金额 = 9)，接着偷窃 5 号房屋 (金额 = 1)。  
> 偷窃到的最高金额 = 2 + 9 + 1 = 12 。

**提示：**

- 1 <= nums.length <= 100
- 0 <= nums[i] <= 400

**解法一** 动态规划

用 `dp[][]` 数组表示到第 i 家时，偷或者不偷可以偷盗到的最大值，答案为数组的最后一组值。

时间复杂度：O($n$)  
空间复杂度：O($2n$)  

<details>
<summary>二维数组</summary>

```java
class Solution {
    public int rob(int[] nums) {
        int[][] dp = new int[nums.length][2];
        int max = 0;
        for (int i = 0; i < nums.length; i++) {
            if (i == 0) {
                dp[i][0] = 0;
                dp[i][1] = nums[i];
            } else {
                dp[i][0] = Math.max(dp[i - 1][0], dp[i - 1][1]);
                dp[i][1] = dp[i - 1][0] + nums[i];
            }
        }
        int[] ans = dp[nums.length - 1];
        return Math.max(ans[0], ans[1]);
    }
}
```

</details>

用二维数组空间复杂度更高，可以精简空间使用一维数组，第i个位置，回溯到 i-1 和 i-2 的位置。

时间复杂度：O($n$)  
空间复杂度：O($2n$)  

<details>
  <summary>一维数组</summary>

```java
class Solution {
    public int rob(int[] nums) {
        if (nums.length == 1) {
            return nums[0];
        }
        if (nums.length == 2) {
            return Math.max(nums[0], nums[1]);
        }
        int[] dp = new int[nums.length];
        dp[0] = nums[0];
        dp[1] = Math.max(nums[0], nums[1]);
        for (int i = 2; i < nums.length; i++) {
            dp[i] = Math.max(dp[i - 2] + nums[i], dp[i - 1]);
        }
        return dp[nums.length - 1];
    }
}
```

</details>

基于上一种写法，还可以继续优化空间复杂度，只用 2 个 int 记录 i-1 和 i-2 的值。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
  <summary>两个数字</summary>

```java
class Solution {

    public int rob(int[] nums) {
        if (nums.length == 1) {
            return nums[0];
        }
        int last1 = nums[0];
        int last0 = Math.max(nums[0], nums[1]);
        for (int i = 2; i < nums.length; i++) {
            int temp = last0;
            last0 = Math.max(last1 + nums[i], last0);
            last1 = temp;
        }
        return last0;
    }
}
```

</details>
---

## [279.完全平方数](https://leetcode.cn/problems/perfect-squares)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数 `n` ，返回 **和** 为 `n` 的完全平方数的最少数量 。

完全平方数 是一个整数，其值等于另一个整数的平方；换句话说，其值等于一个整数自乘的积。例如，`1`、`4`、`9` 和 `16` 都是完全平方数，而 `3` 和 `11` 不是。

**示例 1：**

> 输入：n = 12  
> 输出：3
> 解释：12 = 4 + 4 + 4  

**示例 2：**

> 输入：n = 13
> 输出：2  
> 解释：13 = 4 + 9  

**提示：**

- 1 <= n <= 10<sup>4</sup>

**解法一**：动态规划

f[i] 表示和为 i 的完全平方数的最小值，则计算 f[i] 需要从 1 遍历到$\sqrt{i}$，f[i] 的最大值为 i（1+1+...+1），遍历到位置 j 时，一定可以组成i的组合为 j * j + 1+1+...+1，因此状态转移方程为 `f[i] = min(j, f[i - j*j])`

时间复杂度：O($n \log n$)  
空间复杂度：O($n$)  

<details>
  <summary>动态规划</summary>

```java
class Solution {

    public int numSquares(int n) {
        int[] f = new int[n + 1];
        for (int i = 1; i <= n; i++) {
            int min = Integer.MAX_VALUE;
            for (int j = 1; j * j <= i; j++) {
                min = Math.min(min, f[i - j * j] + 1);
            }
            f[i] = min;
        }
        return f[n];
    }
}
```

</details>

**解法二**：BFS

可以将这些数字看成一棵树，n 是根节点，每一层减去一些完全平方数，当某一层减到 0 时，该层数就是要计算的结果。

```text
        12
       / | \
      /  |  \
    11   8   3
   /|\   |\
  / | \  | \
10  7  2 7  4
 |  |       |
 9  6       0  ← 到达 0
```

时间复杂度：O($n \log n$)  
空间复杂度：O($n$)  

<details>
  <summary>BFS</summary>

  ```java
  class Solution {

    public int numSquares(int n) {
        Deque<Integer> queue = new LinkedList<>();
        int level = 0;
        queue.offer(n);
        Set<Integer> visited = new HashSet<>();
        visited.add(n);
        while (!queue.isEmpty()) {
            level++;
            int size = queue.size();
            for (int i = 0; i < size; i++) {
                int value = queue.poll();
                for (int j = 1; j * j <= value; j++) {
                    int next = value - j*j;
                    if (next == 0) {
                        return level;
                    }
                    if (visited.add(next)) {
                        queue.offer(next);
                    }
                }
                
            }
        }
        return level;
    }
}
```

</details>

**解法三**：四平方和定理

拉格朗日四平方和定理：任何正整数都可以表示为至多 4 个完全平方数之和

时间复杂度：O($\sqrt{n}$)  
空间复杂度：O($1$)  

---

## [300.最长递增子序列](https://leetcode.cn/problems/longest-increasing-subsequence)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数数组 `nums` ，找到其中最长严格递增子序列的长度。

子序列 是由数组派生而来的序列，删除（或不删除）数组中的元素而不改变其余元素的顺序。例如，`[3,6,2,7]` 是数组 `[0,3,1,6,2,2,7]` 的子序列。

**解法一** 动态规划

用 dp[i] 表示子数组 nums[0,i] 的答案，状态转移方程为 `dp[i] = max(..., dp[j])`，其中需要满足 `num[i] > nums[j]`。

<details>
  <summary>动态规划</summary>

```java
class Solution {

    public int lengthOfLIS(int[] nums) {
        int[] dp = new int[nums.length];
        dp[0] = 1;
        int ans = 1;
        for (int i = 1; i < nums.length; i++) {
            int max = 1;
            for(int j = 0; j < i; j++) {
                if (nums[i] > nums[j]) {
                    max = Math.max(max, dp[j] + 1);
                }
            }
            dp[i] = max;
            ans = Math.max(ans, max);
        }
        return ans;
    }
}
```

</details>

**解法二** 贪心 + 二分查找

将递增数组保存下来，记为max[], 需要保证递增数组增长的速度是最慢的才可以尽可能多的插入元素，遍历更新有2个条件：  

1. 当nums[i] > max[len]时，即找到了更大的元素，插入数组中；
2. 当nums[i] <= max[len]时，不需要更新长度，找到第一个比nums[i]更小的元素，将它下一个元素替换成nums[i]

<details>
<summary>贪心 + 二分查找</summary>

```java
class Solution {
    public int lengthOfLIS(int[] nums) {
        int[] range = new int[nums.length];
        int length = 1;
        range[0] = nums[0];
        for (int i = 1; i < nums.length; i++) {
            if (nums[i] > range[length - 1]) {
                range[length++] = nums[i];
            } else {
                int left = 0;
                int right = length;
                while (left < right) {
                    int mid = left + (right - left) / 2;
                    if (range[mid] < nums[i]) {
                        left = mid + 1;
                    } else {
                        right = mid;
                    }
                }
                range[left] = nums[i];
            }
        }
        return length;
    }
}
```

</details>
---

## [322.零钱兑换](https://leetcode.cn/problems/coin-change/description)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数数组 `coins` ，表示不同面额的硬币；以及一个整数 `amount` ，表示总金额。

计算并返回可以凑成总金额所需的 最少的硬币个数 。如果没有任何一种硬币组合能组成总金额，返回 `-1` 。

你可以认为每种硬币的数量是无限的。

**解法一** 动态规划

用 dp[i] 表示 `amount==i` 的解，找到状态转移方程 `dp[i] = min(dp[i - coin[0]], ... , dp[i - coin[j]])`，注意特殊情况，dp[i] 无解时，存 -1

<details>
  <summary>动态规划</summary>

  ```java
    public int coinChange(int[] coins, int amount) {
        int[] dp = new int[amount + 1];
        dp[0] = 0;
        // dp[i] = min(dp[i - coins[j]] ...) + 1;
        for (int i = 1; i <= amount; i++) {
            int min = Integer.MAX_VALUE;
            for (int j = 0; j < coins.length; j++) {
                if (coins[j] > i) {
                   continue; 
                }
                if (dp[i - coins[j]] < 0) {
                    continue;
                }
                min = Math.min(min, dp[i - coins[j]] + 1);
            }
            dp[i] = min == Integer.MAX_VALUE ? -1 : min;
        }
        return dp[amount];
    }
  ```

</details>

**解法二** 回溯

当 amount 的值非常大时，回溯法会超时，不建议用此方法。

---

## [416.分割等和子集](https://leetcode.cn/problems/partition-equal-subset-sum)

难度: 🟡 Medium ⭐️⭐️⭐️⭐️

给你一个 只包含正整数 的 **非空** 数组 `nums` 。请你判断是否可以将这个数组分割成两个子集，使得两个子集的元素和相等。

**示例 1：**

> 输入：nums = [1,5,11,5]  
> 输出：true  
> 解释：数组可以分割成 [1, 5, 5] 和 [11] 。  

**示例 2：**

> 输入：nums = [1,2,3,5]  
> 输出：false  
> 解释：数组不能分割成两个元素和相等的子集。  

**提示：**

- 1 <= nums.length <= 200
- 1 <= nums[i] <= 100

**解法一** 动态规划 + 二维数组

转化为 0-1 背包问题，从数组中选出若干个数，能否使这些数的和恰好是所有元素和的一半。

先排除特殊无解的情况：

- 数组只有1个元素
- 所有元素之和是奇数
- 数组中有一个数超过了总和的一半，取最大值

定义二维数组dp，共 `nums.length` 行，`target + 1`列，`dp[i][j]`表示`nums[0, i]`中选取一些数，是否可以使这些数字之和等于j，那么有初始值：

- `dp[i][0] = true`，表示任何数字都不选，和为0
- `dp[0][nums[0]] = true`，表示只选择数组中第一个元素，和为nums[0]

状态转移方程`dp[i][j]`的取值，为分2种情况：

1. 当 `nums[i] <= j` 时，表示所选取的数没超过 `target` 值，`nums[i]` 可选可不选，`dp[i][j] = dp[i - 1][j - nums[i]] || dp[i - 1][j]`
   - 选 `nums[i]` 时，往前回溯一步，看其是否可以达到 `target - nums[i]`，即取`dp[i - 1][j - nums[i]]`
   - 不选 `nums[i]` 时，往前回溯一步，看其是否可以达到 `target`，即取 `dp[i - 1][j]`
2. 当 `nums[i] > j` 时，表示第i个数已经超过了 `target`，必然是不可选的，只能往前回溯一步，看是否能满足条件，即取 `dp[i - 1][j]`

时间复杂度：O($n \cdot \mathrm{target}$)  
空间复杂度：O($n \cdot \mathrm{target}$)  

<details>
  <summary>二维数组</summary>

```java
class Solution {
    public boolean canPartition(int[] nums) {
        if (nums.length < 2) {
            return false;
        }
        int sum = 0;
        int max = Integer.MIN_VALUE;
        for (int n : nums) {
            sum += n;
            max = Math.max(max, n);
        }
        if (sum % 2 == 1) {
            return false;
        }
        int target = sum / 2;
        if (max > target) {
            // more than half
            return false;
        }
        boolean[][] dp = new boolean[nums.length][target + 1];
        for (int i = 0; i < nums.length; i++) {
            dp[i][0] = true;
        }
        dp[1][nums[0]] = true;
        for (int i = 1; i < nums.length; i++) {
            for (int j = 1; j <= target; j++) {
                if (nums[i] <= j) {
                    dp[i][j] = dp[i - 1][j] || dp[i - 1][j - nums[i]];
                } else {
                    dp[i][j] = dp[i - 1][j];
                }
            }
        }
        return dp[nums.length - 1][target];
    }
}
```

</details>

**解法二** 动态规划 + 一维数组

解法一中，使用二维数组有额外的空间复杂度，两种条件中都只用到了 `dp[i - 1]` 的值，可以使用一维数组节省空间复杂度，但是需要注意第二层循环需要从大到小遍历。

时间复杂度：O($n \cdot \mathrm{target}$)  
空间复杂度：O($\mathrm{target}$)

<details>
  <summary>二维数组</summary>

```java
class Solution {
    public boolean canPartition(int[] nums) {
        int sum = 0;
        int max = 0;

        for (int n: nums) {
            sum+= n;
            max = Math.max(n, max);
        }

        if (sum % 2 == 1) {
            // 和为奇数
            return false;
        }

        int target = sum / 2;
        if (max > target) {
            // 有一个数超过了 50%
            return false;
        }

        boolean[] dp = new boolean[target + 1];
        dp[0] = true;

        for (int i: nums) {
            for (int j = target; j >= i; j--) {
                dp[j] = dp[j] || dp[j - i];
            }
        }
        return dp[target];
    }
}
```

</details>
