# 双指针

## [11.盛水最多的容器](https://leetcode.cn/problems/container-with-most-water)

难度: 🟡 Medium ⭐️⭐️

给定一个长度为 `n` 的整数数组 `height` 。有 `n` 条垂线，第 `i` 条线的两个端点是 `(i, 0)` 和 `(i, height[i])` 。

找出其中的两条线，使得它们与 `x` 轴共同构成的容器可以容纳最多的水。

返回容器可以储存的最大水量。

说明：你不能倾斜容器。

示例 1：

![1](https://aliyun-lc-upload.oss-cn-hangzhou.aliyuncs.com/aliyun-lc-upload/uploads/2018/07/25/question_11.jpg)

> 输入：[1,8,6,2,5,4,8,3,7]  
> 输出：49
> 解释：图中垂直线代表输入数组 [1,8,6,2,5,4,8,3,7]。在此情况下，容器能够容纳水（表示为蓝色部分）的最大值为 49。  

**示例 2：**

> 输入：height = [1,1]  
> 输出：1  

**提示：**

- n == height.length
- 2 <= n <= 10<sup>5</sup>
- 0 <= height[i] <= 10<sup>4</sup>

**解法一** 双指针

短板效应，始终去更新短板才可能围成更大高度。左右指针初始指向边界，高度较小的指针向中心移动，移动过程中实时计算面积。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>双指针</summary>

```java
class Solution {
    public int maxArea(int[] height) {
        int max = 0;
        int left = 0;
        int right = height.length - 1;
        while (left < right) {
            if (height[left] < height[right]) {
                max = Math.max(max, height[left] * (right - left));
                left++;
            } else {
                max = Math.max(max, height[right] * (right - left));
                right--;
            }
            
        }
        return max;
    }
}
```

</details>

还有一种写法，每次计算完高度后，左右指针尽可能向更高的更高的高度移动，平均时间更优。

<details>
<summary>双指针</summary>

```java
class Solution {
    public int maxArea(int[] height) {
        int max = 0;
        int left = 0;
        int right = height.length - 1;
        while (left < right) {
            int w = right - left;
            int h = Math.min(height[left], height[right]);
            max = Math.max(max, w * h);
            while (left < right && height[left] <= h) {
                left++;
            }
            while (left < right && height[right] <= h) {
                right--;
            }
        }
        return max;
    }
}
```

</details>
---

## [26. 删除有序数组中的重复项](https://leetcode.cn/problems/remove-duplicates-from-sorted-array)

难度: 🟢 Easy ⭐

给定一个按 **非递减顺序** 排列的整数数组 `nums`。设 `k` 为 `nums` 中不同元素的数量。

你的任务是：

- [**原地**](http://baike.baidu.com/item/%E5%8E%9F%E5%9C%B0%E7%AE%97%E6%B3%95) 修改 `nums`，使其前 `k` 个元素按照排序顺序包含每个不同的值，且每个值恰好出现一次。
- 返回 `k`。

只会检查 `nums` 的前 `k` 个元素。剩余元素可以是任意值，并且你不需要改变数组的长度。

**自定义判题：**

判题程序将使用以下代码测试你的解答：

>
```java
    int[] nums = [...]; // 输入数组  
    int[] expectedNums = [...]; // 长度正确的预期答案  
    int k = removeDuplicates(nums); // 调用你的实现  
    assert k == expectedNums.length;  
    for (int i = 0; i < k; i++) {  
        assert nums[i] == expectedNums[i];  
    }  
```
>

如果所有断言都通过，那么你的解答将被 **接受**。

**示例 1：**

> **输入：** nums = [1,1,2]  
> **输出：** 2, nums = [1,2,_]  
> **解释：** 你的函数应该返回 k = 2，并且 nums 的前两个元素分别为 1 和 2。  
> 返回的 k 之后的元素是什么并不重要（因此用下划线表示）。  

**示例 2：**

> **输入：** nums = [0,0,1,1,1,2,2,3,3,4]  
> **输出：** 5, nums = [0,1,2,3,4,_,_,_,_,_]  
> **解释：** 你的函数应该返回 k = 5，并且 nums 的前五个元素分别为 0、1、2、3 和 4。  
> 返回的 k 之后的元素是什么并不重要（因此用下划线表示）。  

**提示：**

- `1 <= nums.length <= 3 * 10⁴`
- `-100 <= nums[i] <= 100`
- `nums` 已按 **非递减** 顺序排列。

**解法一** 快慢指针

两个指针，如果两个指针的位置元素一样，移动快指针，直到不等，此时慢指针的位置先移动 1 位，将快指针位置的值赋给慢指针位置。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>快慢指针</summary>

```java
class Solution {
    public int removeDuplicates(int[] nums) {
        int slow = 0;
        int fast = 0;
        while (fast < nums.length) {
            if (nums[slow] == nums[fast]) {
                fast++;
            } else {
                slow++;
                nums[slow] = nums[fast];
            }
        }
        return slow + 1;
    }
}
```

</details>

还有另一种写法，从位置 1 开始，比较 `fast` 和 `fast-1`。

<details>
<summary>快慢指针</summary>

```java
class Solution {
    public int removeDuplicates(int[] nums) {
        int slow = 0;
        int fast = 0;
        while (fast < nums.length) {
            if (nums[slow] == nums[fast]) {
                fast++;
            } else {
                slow++;
                nums[slow] = nums[fast];
            }
        }
        return slow + 1;
    }
}
```

</details>
---

## [27. 移除元素](https://leetcode.cn/problems/remove-element)

难度: 🟢 Easy ⭐

给你一个数组 `nums`__和一个值 `val`，你需要 **[原地](https://baike.baidu.com/item/%E5%8E%9F%E5%9C%B0%E7%AE%97%E6%B3%95)** 移除所有数值等于 `val` 的元素。元素的顺序可能发生改变。然后返回 `nums` 中与 `val` 不同的元素的数量。

假设 `nums` 中不等于 `val` 的元素数量为 `k`，要通过此题，您需要执行以下操作：

- 更改 `nums` 数组，使 `nums` 的前 `k` 个元素包含不等于 `val` 的元素。`nums` 的其余元素和 `nums` 的大小并不重要。
- 返回 `k`。

**用户评测：**

评测机将使用以下代码测试您的解决方案：

>
```java
int[] nums = [...]; // 输入数组
int val = ...; // 要移除的值
int[] expectedNums = [...]; // 长度正确的预期答案。
                            // 它以不等于 val 的值排序。

int k = removeElement(nums, val); // 调用你的实现

assert k == expectedNums.length;
sort(nums, 0, k); // 排序 nums 的前 k 个元素
for (int i = 0; i < k; i++) {
    assert nums[i] == expectedNums[i];
}
```
>

如果所有的断言都通过，你的解决方案将会 **通过**。

**示例 1：**

> **输入：** nums = [3,2,2,3], val = 3  
> **输出：** 2, nums = [2,2,_,_]  
> **解释：** 你的函数应该返回 k = 2, 并且 nums__ 中的前两个元素均为 2。  
> 你在返回的 k 个元素之外留下了什么并不重要（因此它们并不计入评测）。  

**示例 2：**

> **输入：** nums = [0,1,2,2,3,0,4,2], val = 2  
> **输出：** 5, nums = [0,1,4,0,3,_,_,_]  
> **解释：** 你的函数应该返回 k = 5，并且 nums 中的前五个元素为 0,0,1,3,4。  
> 注意这五个元素可以任意顺序返回。  
> 你在返回的 k 个元素之外留下了什么并不重要（因此它们并不计入评测）。  

**提示：**

- `0 <= nums.length <= 100`
- `0 <= nums[i] <= 50`
- `0 <= val <= 100`

**解法一** 暴力解法

[不推荐] 直接2层循环，遇到重复的元素，把后面的元素都覆盖到前面。

<details>
<summary>暴力遍历</summary>
  
```java
class Solution {
    public int removeElement(int[] nums, int val) {
        int k = 0;
        for (int i = 0; i < nums.length - k;) {
            if (nums[i] != val) {
                i++;
                continue;
            }
            k++;
            for (int j = i; j < nums.length - 1; j++) {
                nums[j] = nums[j + 1];
            }
        }
        return nums.length - k;
    }
}
```

</details>

**解法二** 快慢指针

快慢指针，遇到和 val 相同的元素，快指针移动，否则慢指针移动。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>快慢指针</summary>

```java
class Solution {
    public int removeElement(int[] nums, int val) {
        int slow = 0;
        int fast = 0;
        while (fast < nums.length) {
            if (nums[fast] == val) {
                fast++;
            } else {
                nums[slow++] = nums[fast++];
            }
        }
        return slow;
    }
}
```

</details>

**解法三** 左右指针

由于题目中说可以改变数组的顺序，可以使用左右指针。

1. 初始时分别指向数组的首尾
2. 遇到和 val 值相同的元素时，把末尾的值覆盖到 left 处，右指针向左移动
3. 和 val 值不同的元素，把左指针向右移动

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>快慢指针</summary>

```java
class Solution {
    public int removeElement(int[] nums, int val) {
        int left = 0;
        int right = nums.length - 1;
        while (left <= right) {
            if (nums[left] == val) {
                nums[left] = nums[right];
                right--;
            } else {
                left++;
            }
        }
        return left;
    }
}
```

</details>
---

## [42. 接雨水](https://leetcode.cn/problems/trapping-rain-water)

难度: 🔴 Hard ⭐⭐⭐

给定 `n` 个非负整数表示每个宽度为 `1` 的柱子的高度图，计算按此排列的柱子，下雨之后能接多少雨水。

**示例 1：**

![图片](https://assets.leetcode.cn/aliyun-lc-upload/uploads/2018/10/22/rainwatertrap.png)

> **输入：** height = [0,1,0,2,1,0,1,3,2,1,2,1]  
> **输出：** 6  
> **解释：** 上面是由数组 [0,1,0,2,1,0,1,3,2,1,2,1] 表示的高度图，在这种情况下，可以接 6 个单位的雨水（蓝色部分表示雨水）。  

**示例 2：**

> **输入：** height = [4,2,0,3,2,5]  
> **输出：** 9  

**提示：**

- `n == height.length`
- `1 <= n <= 2 * 10⁴`
- `0 <= height[i] <= 10⁵`

**解法一** 双指针

从两端向中间移动，维护左右两边的最大高度，雨水量取决于两边较小值。

时间复杂度：O($n$)
空间复杂度：O($1$)

<details>
<summary>双指针</summary>

```java
class Solution {

    public int trap(int[] height) {
        if (height == null || height.length == 0) {
            return 0;
        }
        int left = 0;
        int right = height.length - 1;
        int leftMax = 0;
        int rightMax = 0;
        int water = 0;
        while (left < right) {
            if (height[left] < height[right]) {
                if (height[left] >= leftMax) {
                    leftMax = height[left];
                } else {
                    water += leftMax - height[left];
                }
                left++;
            } else {
                if (height[right] >= rightMax) {
                    rightMax = height[right];
                } else {
                    water += rightMax - height[right];
                }
                right--;
            }
        }
        return water;
    }
}
```

</details>

**解法二** 动态规划

先预处理出每个位置左边最大值和右边最大值，然后遍历计算每个位置能接的雨水。

时间复杂度：O($n$)
空间复杂度：O($n$)

<details>
<summary>动态规划</summary>

```java
public int trap(int[] height) {
    int n = height.length;
    if (n == 0) return 0;

    // 左边最大值数组
    int[] leftMax = new int[n];
    leftMax[0] = height[0];
    for (int i = 1; i < n; i++) {
        leftMax[i] = Math.max(leftMax[i - 1], height[i]);
    }

    // 右边最大值数组
    int[] rightMax = new int[n];
    rightMax[n - 1] = height[n - 1];
    for (int i = n - 2; i >= 0; i--) {
        rightMax[i] = Math.max(rightMax[i + 1], height[i]);
    }

    // 计算每个位置能接的雨水
    int water = 0;
    for (int i = 0; i < n; i++) {
        water += Math.min(leftMax[i], rightMax[i]) - height[i];
    }

    return water;
}
```

</details>

**解法三** 单调栈

使用栈保存下标，遇到比栈顶低的柱子就计算积水，利用单调栈的性质减少计算量。

时间复杂度：O($n$)
空间复杂度：O($n$)

<details>
<summary>单调栈</summary>

```java
public int trap(int[] height) {
    int n = height.length;
    Deque<Integer> stack = new ArrayDeque<>();
    int water = 0;

    for (int i = 0; i < n; i++) {
        while (!stack.isEmpty() && height[i] > height[stack.peek()]) {
            int top = stack.pop();
            if (stack.isEmpty()) break;
            int left = stack.peek();
            int right = i;
            int width = right - left - 1;
            int heightDiff = Math.min(height[left], height[right]) - height[top];
            water += width * heightDiff;
        }
        stack.push(i);
    }

    return water;
}
```

</details>
---

## [80. 删除有序数组中的重复项 II](https://leetcode.cn/problems/remove-duplicates-from-sorted-array-ii)

难度: 🟡 Medium ⭐⭐

给定一个按 **非递减顺序** 排列的整数数组 `nums`，请你 [**原地**](http://baike.baidu.com/item/%E5%8E%9F%E5%9C%B0%E7%AE%97%E6%B3%95) 删除部分重复元素，使得每个不同的元素 **最多出现两次**。元素的 **相对顺序** 应保持 **不变**。

由于在某些语言中无法改变数组的长度，因此必须将结果放在数组 `nums` 的**前半部分**。更准确地说，如果删除重复元素后有 `k` 个元素，那么 `nums` 的前 `k` 个元素应该保存最终结果。前 `k` 个元素之后的内容无关紧要。

将最终结果放入 `nums` 的前 `k` 个位置后，返回 `k`。

**不要** 为另一个数组分配额外空间。你必须使用 O(1) 的额外内存，**通过 [原地](http://baike.baidu.com/item/%E5%8E%9F%E5%9C%B0%E7%AE%97%E6%B3%95) 修改输入数组** 来完成此操作。

**自定义判题：**

判题程序将使用以下代码测试你的解答：

>
```java
 int[] nums = [...]; // 输入数组  
 int[] expectedNums = [...]; // 长度正确的预期答案  
 int k = removeDuplicates(nums); // 调用你的实现  
 assert k == expectedNums.length;  
 for (int i = 0; i < k; i++) {  
     assert nums[i] == expectedNums[i];  
 }
```
>

如果所有断言都通过，那么你的解答将被 **接受**。

**示例 1：**

> **输入：** nums = [1,1,1,2,2,3]  
> **输出：** 5, nums = [1,1,2,2,3,_]  
> **解释：** 你的函数应该返回 k = 5，并且 nums 的前五个元素分别为 1、1、2、2 和 3。  
> 返回的 k 之后的元素是什么并不重要（因此用下划线表示）。  

**示例 2：**

> **输入：** nums = [0,0,1,1,1,1,2,3,3]  
> **输出：** 7, nums = [0,0,1,1,2,3,3,_,_]  
> **解释：** 你的函数应该返回 k = 7，并且 nums 的前七个元素分别为 0、0、1、1、2、3 和 3。  
> 返回的 k 之后的元素是什么并不重要（因此用下划线表示）。  

**提示：**

- `1 <= nums.length <= 3 * 10⁴`
- `-10⁴ <= nums[i] <= 10⁴`
- `nums` 已按 **非递减** 顺序排列。

**解法一** 双指针

仍然使用快慢指针，只是变成了检查 nums[slow−2] 和 nums[fast] 是否相同，相同则快指针多走一步，否则快慢指针一起走。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>双指针</summary>

```java
class Solution {
    public int removeDuplicates(int[] nums) {
        int slow = 2;
        int fast = 2;
        while (fast < nums.length) {
            if (nums[fast] == nums[slow - 2]) {
                fast++;
            } else {
                nums[slow++] = nums[fast++];
            }
        }
        return slow;
    }
}
```

</details>
---

## [88. 合并两个有序数组](https://leetcode.cn/problems/merge-sorted-array)

难度: 🟢 Easy ⭐

给你两个按 **非递减顺序** 排列的整数数组 `nums1`__和 `nums2`，另有两个整数 `m` 和 `n` ，分别表示 `nums1` 和 `nums2` 中的元素数目。

请你 **合并** `nums2`__到 `nums1` 中，使合并后的数组同样按 **非递减顺序** 排列。

**注意：**最终，合并后数组不应由函数返回，而是存储在数组 `nums1` 中。为了应对这种情况，`nums1` 的初始长度为 `m + n`，其中前 `m` 个元素表示应合并的元素，后 `n` 个元素为 `0` ，应忽略。`nums2` 的长度为 `n` 。

**示例 1：**

> **输入：** nums1 = [1,2,3,0,0,0], m = 3, nums2 = [2,5,6], n = 3  
> **输出：** [1,2,2,3,5,6]  
> **解释：** 需要合并 [1,2,3] 和 [2,5,6] 。  
> 合并结果是 [_**1** _,_**2** _,2,_**3**_,5,6] ，其中斜体加粗标注的为 nums1 中的元素。  

**示例 2：**

> **输入：** nums1 = [1], m = 1, nums2 = [], n = 0  
> **输出：** [1]  
> **解释：** 需要合并 [1] 和 [] 。  
> 合并结果是 [1] 。  

**示例 3：**

> **输入：** nums1 = [0], m = 0, nums2 = [1], n = 1  
> **输出：** [1]  
> **解释：** 需要合并的数组是 [] 和 [1] 。  
> 合并结果是 [1] 。  
> 注意，因为 m = 0 ，所以 nums1 中没有元素。nums1 中仅存的 0 仅仅是为了确保合并结果可以顺利存放到 nums1 中。  

**提示：**

- `nums1.length == m + n`
- `nums2.length == n`
- `0 <= m, n <= 200`
- `1 <= m + n <= 200`
- `-10⁹ <= nums1[i], nums2[j] <= 10⁹`

**进阶：**你可以设计实现一个时间复杂度为 `O(m + n)` 的算法解决此问题吗？

**解法一** 双指针

用两个指针分别记录在两个数组中的位置，防止 `num1` 中的元素被覆盖，需要倒序遍历，每次比较指向两个数组中的元素，将较大的元素放到 num1 末尾。

时间复杂度：O($m + n$)  
空间复杂度：O($1$)  

<details>
<summary>逆序双指针</summary>

```java
class Solution {
    public void merge(int[] nums1, int m, int[] nums2, int n) {
        int i = m - 1;
        int j = n - 1;
        int index = m + n - 1;
        while (index >= 0) {
            int v;
            if (i >= 0 && j >= 0) {
                if (nums1[i] > nums2[j]) {
                    v = nums1[i--];
                } else {
                    v = nums2[j--];
                }
            } else if (i >= 0) {
                v = nums1[i--];
            } else if (j >= 0) {
                v = nums2[j--];
            } else {
                break;
            }
            nums1[index--] = v;
        }
    }
}
```

</details>
---

## [167. 两数之和 II - 输入有序数组](https://leetcode.cn/problems/two-sum-ii-input-array-is-sorted)

难度: 🟡 Medium ⭐⭐

给你一个下标从 **1** 开始的整数数组 `numbers` ，该数组已按**__非递减顺序排列**。

请你从数组中找出满足相加之和等于目标数 `target` 的 **两个** 数。令这两个数分别是 `numbers[index<sub>1</sub>]` 和 `numbers[index<sub>2</sub>]` ，其中 `1 <= index<sub>1</sub> < index<sub>2</sub> <= numbers.length` 。

以长度为 2 的整数数组 `[index<sub>1</sub>, index<sub>2</sub>]` 的形式返回这两个整数的下标 `index<sub>1</sub>`**和**`index<sub>2</sub>`。

你可以假设每个输入 **只对应唯一的答案** ，而且你 **不可以** 重复使用相同的元素。

你所设计的解决方案必须只使用常数级的额外空间。

**示例 1：**

> **输入：** numbers = [**2**,**7**,11,15], target = 9  
> **输出：** [1,2]  
> **解释：** 2 与 7 之和等于目标数 9 。因此 index<sub>1</sub> = 1, index<sub>2</sub> = 2 。返回 [1, 2] 。  

**示例 2：**

> **输入：** numbers = [**2**,3,**4**], target = 6  
> **输出：** [1,3]  
> **解释：** 2 与 4 之和等于目标数 6 。因此 index<sub>1</sub> = 1, index<sub>2</sub> = 3 。返回 [1, 3] 。  

**示例 3：**

> **输入：** numbers = [**-1**,**0**], target = -1  
> **输出：** [1,2]  
> **解释：** -1 与 0 之和等于目标数 -1 。因此 index<sub>1</sub> = 1, index<sub>2</sub> = 2 。返回 [1, 2] 。  

**提示：**

- `2 <= numbers.length <= 3 * 10⁴`
- `-1000 <= numbers[i] <= 1000`
- `numbers` 按 **非递减顺序** 排列
- `-1000 <= target <= 1000`
- **仅存在一个有效答案**

**解法一** 双指针

由于数组有序，只需要两个指针分别指向数组首尾，两数之和比 target 小时，说明需要更大的数，将左指针右移，反之将右指针左移。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>双指针</summary>

```java
class Solution {
    public int[] twoSum(int[] numbers, int target) {
        int left = 0;
        int rihgt = numbers.length - 1;
        int sum;
        while (left < rihgt) {
            sum = numbers[left] + numbers[rihgt];
            if (sum == target) {
                return new int[] { left + 1, rihgt + 1};
            } else if (sum < target) {
                left++;
            } else {
                rihgt--;
            }
        }
        return new int[] { -1, -1 };
    }
}
```

</details>
---

## [392. 判断子序列](https://leetcode.cn/problems/is-subsequence)

难度: 🟢 Easy ⭐⭐

给定字符串 **s** 和 **t** ，判断 **s** 是否为 **t** 的子序列。

字符串的一个子序列是原始字符串删除一些（也可以不删除）字符而不改变剩余字符相对位置形成的新字符串。（例如，`"ace"`是`"abcde"`的一个子序列，而`"aec"`不是）。

**进阶：**

如果有大量输入的 S，称作 S1, S2, ... , Sk 其中 k >= 10亿，你需要依次检查它们是否为 T 的子序列。在这种情况下，你会怎样改变代码？

**示例 1：**

> **输入：** s = "abc", t = "ahbgdc"  
> **输出：** true  

**示例 2：**

> **输入：** s = "axc", t = "ahbgdc"  
> **输出：** false  

**提示：**

- `0 <= s.length <= 100`
- `0 <= t.length <= 10^4`
- 两个字符串都只由小写字符组成。

**解法一** 快慢指针

快慢指针分别指向两个字符串，字符相同就一起走，字符不同就只走快指针。最终看慢指针走完后，是否走到了 s 字符串的最后。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>双指针</summary>

```java
class Solution {
    public boolean isSubsequence(String s, String t) {
        char[] ss = s.toCharArray();
        char[] tt = t.toCharArray();

        int slow = 0;
        int fast = 0;
        while (slow < ss.length && fast < tt.length) {
            if (ss[slow] == tt[fast]) {
                slow++;
                fast++;
            } else {
                fast++;
            }
        }
        return ss.length == slow;
    }
}
```

</details>

双指针还有一种写法是固定左边界，用二分法查找右边界，不过这种写法的时间复杂度是 O($n \log n$)。

<details>
<summary>双指针 + 二分查找</summary>

```java
class Solution {
    public int[] twoSum(int[] numbers, int target) {
        for (int i = 0; i < numbers.length; i++) {
            int left = i + 1;
            int rihgt = numbers.length - 1;
            while (left <= rihgt) {
                int mid = left + (rihgt - left) / 2;
                int sum = numbers[i] + numbers[mid];
                if (sum == target) {
                    return new int[] { i + 1, mid + 1 };
                } else if (sum < target) {
                    left = mid + 1;
                } else {
                    rihgt = mid - 1;
                }
            }
        }
        return new int[] { -1, -1 };
    }
}
```

</details>

---
