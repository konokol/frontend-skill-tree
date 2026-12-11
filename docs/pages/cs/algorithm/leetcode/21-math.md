# 数学问题

## [9.回文数](https://leetcode.cn/problems/palindrome-number)

难度: 🟢 Easy ⭐️⭐️

给你一个整数 x ，如果 x 是一个回文整数，返回 true ；否则，返回 false 。

回文数是指正序（从左向右）和倒序（从右向左）读都是一样的整数。

例如，121 是回文，而 123 不是。

**示例 1：**

> 输入：x = 121  
> 输出：true  

**示例 2：**

> 输入：x = -121  
> 输出：false  
> 解释：从左向右读, 为 -121 。 从右向左读, 为 121- 。因此它不是一个回文数。

**示例 3：**

> 输入：x = 10
> 输出：false
> 解释：从右向左读, 为 01 。因此它不是一个回文数。

**提示：**

- -231 <= x <= 231 - 1

进阶：你能不将整数转为字符串来解决这个问题吗？

**解法一** 反转数字

直接通过除 10 来反转数字，当反转的数字和非反转的数字一样时，就是回文数。

时间复杂度：O($\log n$)，因为 int 是定长，所以实际是 O($1$)  
空间复杂度：O($1$)  

<details>
    <summary>反转数字</summary>

```java
class Solution {
    public boolean isPalindrome(int x) {
        if (x < 0) {
            return false;
        }
        int y = 0;
        int n = x;
        while (n > 0) {
            y = y * 10 + n % 10;
            n /= 10;
        }
        return x == y;
    }
}
```

</details>
