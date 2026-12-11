# 贪心算法

---

## [45.跳跃游戏II](https://leetcode.cn/problems/jump-game-ii)

难度: 🟡 Medium ⭐️⭐️⭐️

给定一个长度为 `n` 的 `0` 索引整数数组 `nums`。初始位置为 `nums[0]`。

每个元素 `nums[i]` 表示从索引 `i` 向后跳转的最大长度。换句话说，如果你在 `nums[i]` 处，你可以跳转到任意 `nums[i + j]` 处:

- `0 <= j <= nums[i]`
- `i + j < n`
  
返回到达 `nums[n - 1]` 的最小跳跃次数。生成的测试用例可以到达 `nums[n - 1]`。

**示例 1:**

> 输入: nums = [2,3,1,1,4]  
> 输出: 2  
> 解释: 跳到最后一个位置的最小跳跃数是 2。  
> 从下标为 0 跳到下标为 1 的位置，跳 1 步，然后跳 3 步到达数组的最后一个位置。  

**示例 2:**

> 输入: nums = [2,3,0,1,4]  
> 输出: 2  

**提示:**

- 1 <= nums.length <= 10<sup>4</sup>
- 0 <= nums[i] <= 1000
- 题目保证可以到达 n - 1

**解法一** 正向查找

贪心算法，记录每次可以到达的最远位置，记为边界，从左往右遍历，遇到边界，次数+1。注意只需要遍历到 n-1 的位置。

<details>
  <summary>正向查找</summary>

```java
class Solution {
    public int jump(int[] nums) {
        int max = 0;
        int steps = 0;
        int end = 0;
        
        for (int i = 0; i < nums.length - 1; i++) {
            max = Math.max(max, i + nums[i]);
            if (i == end) {
                end = max;
                steps++;
            }
        }
        return steps;
    }
}
```

</details>

---

## [55.跳跃游戏](https://leetcode.cn/problems/jump-game)

难度: 🟡 Medium ⭐️⭐️

给你一个非负整数数组 `nums` ，你最初位于数组的 **第一个下标** 。数组中的每个元素代表你在该位置可以跳跃的最大长度。

判断你是否能够到达最后一个下标，如果可以，返回 `true` ；否则，返回 `false` 。

**解法一** 贪心算法

记录可以到达的最远的距离，如果最远的距离小于当前位置，说明当前位置不可达，返回false。否则更新最远位置。

**示例 1：**

> 输入：nums = [2,3,1,1,4]  
> 输出：true  
> 解释：可以先跳 1 步，从下标 0 到达下标 1, 然后再从下标 1 跳 3 步到达最后一个下标。  

**示例 2：**

> 输入：nums = [3,2,1,0,4]  
> 输出：false  
> 解释：无论怎样，总会到达下标为 3 的位置。但该下标的最大跳跃长度是 0 ， 所以永远不可能到达最后一个下标。  

**提示：**

- 1 <= nums.length <= 10<sup>4</sup>
- 0 <= nums[i] <= 10<sup>5</sup>

**解法一** 贪心

只需要记录每个位置可以到达的最远距离即可，遍历过程中不断更新最远距离，如果发现有一个最远距离到不到某一个下标，则后续的位置永远到不了。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
  <summary>贪心</summary>

  ```java
    public boolean canJump(int[] nums) {
        int max = 0;
        for (int i = 0; i < nums.length; i++) {
            if (max < i) {
                return false;
            }
            max = Math.max(max, nums[i] + i);
        }
        return true;

    }
  ```

</details>

---

## [121.买卖股票的最佳时机](https://leetcode.cn/problems/best-time-to-buy-and-sell-stock/description)

难度: 🟢 Easy ⭐️⭐️

给定一个数组 `prices` ，它的第 `i` 个元素 `prices[i]` 表示一支给定股票第 `i` 天的价格。

你只能选择 **某一天** 买入这只股票，并选择在 **未来的某一个不同的日子** 卖出该股票。设计一个算法来计算你所能获取的最大利润。

返回你可以从这笔交易中获取的最大利润。如果你不能获取任何利润，返回 0 。

**解法一** 贪心

由于只能买卖一次，只需要找到一个递增数列，最大值为递增数列的首尾差。采用一次遍历的方式，每一天只能买入和卖出，一次遍历，当前元素比最小值小，最小值记为当前元素，即买入价格。否则，当天卖出，计算卖出的最大利润。

<details>
  <summary>贪心</summary>

  ```java
    public int maxProfit(int[] prices) {
        int min = Integer.MAX_VALUE;
        int maxProfit = 0;
        for (int i = 0; i < prices.length; i++) {
            if (prices[i] <= min) {
                min = prices[i];
            } else {
                maxProfit = Math.max(maxProfit, prices[i] - min);
            }
        }
        return maxProfit;
    }
  ```

 一种更简单的写法：

```java
class Solution {

      public int maxProfit(int[] prices) {
        int min = prices[0];
        int profit = 0;
        for (int price: prices) {
            min = Math.min(price, min);
            profit = Math.max(profit, price - min);
        }
        return profit;
    }
}
```

</details>

## [763.划分字母区间](https://leetcode.cn/problems/partition-labels/description)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个字符串 `s` 。我们要把这个字符串划分为尽可能多的片段，同一字母最多出现在一个片段中。例如，字符串 `"ababcc"` 能够被分为 `["abab", "cc"]`，但类似 `["aba", "bcc"]` 或 `["ab", "ab", "cc"]` 的划分是非法的。

注意，划分结果需要满足：将所有划分结果按顺序连接，得到的字符串仍然是 `s` 。

返回一个表示每个字符串片段的长度的列表。

**解法一** 贪心算法

第一步，记录每个字符出现的最后的下标
第二步，划分的区间的起始和终止位置，初始start和end都为0，遍历字符找到当前字符的最后位置(当前位置的最右值和end取最大值)
第三步，当end和当前位置的最大值相等时，[start, end]区间内的字符是合法的最大区间，添加到答案中，从end+1的位置继续开始此过程。

<details>
  <summary>贪心</summary>

```java
class Solution {
    public List<Integer> partitionLabels(String s) {
        char[] arr = s.toCharArray();
        int[] last = new int[26];
        for (int i = 0; i < arr.length; i++) {
            last[arr[i] - 'a'] = i;
        }

        List<Integer> ans = new LinkedList<>();
        int start = 0;
        int end = 0;
        for (int i = 0; i < arr.length; i++) {
            end = Math.max(end, last[arr[i] - 'a']);
            if (end == i) {
                ans.add(end - start + 1);
                start = end + 1;
            }
        }
        return ans;
    }
}
```

</details>
