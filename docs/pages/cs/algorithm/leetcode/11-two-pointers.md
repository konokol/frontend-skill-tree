# 双指针

---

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

左右指针初始指向边界，高度较小的指针向中心移动，移动过程中实时计算面积。

时间复杂度：O(n)  
空间复杂度：O(1)  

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
---

## [42.接雨水](https://leetcode.cn/problems/trapping-rain-water/description)

难度: 🔴 Hard ⭐️⭐️⭐️

给定 n 个非负整数表示每个宽度为 1 的柱子的高度图，计算按此排列的柱子，下雨之后能接多少雨水。

**解法一** 双指针

从两端向中间移动，维护左右两边的最大高度，雨水量取决于两边较小值。

<details>
  <summary>双指针</summary>

```java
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
```

</details>

**解法二** 动态规划

先预处理出每个位置左边最大值和右边最大值，然后遍历计算每个位置能接的雨水。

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

## [88. 合并两个有序数组](https://leetcode.cn/problems/merge-sorted-array)

难度: 🟢 Easy ⭐

给你两个按 **非递减顺序** 排列的整数数组 `nums1`__和 `nums2`，另有两个整数 `m` 和 `n` ，分别表示 `nums1` 和 `nums2` 中的元素数目。

请你 **合并** `nums2`__到 `nums1` 中，使合并后的数组同样按 **非递减顺序** 排列。

**注意：**最终，合并后数组不应由函数返回，而是存储在数组 `nums1` 中。为了应对这种情况，`nums1` 的初始长度为 `m + n`，其中前 `m` 个元素表示应合并的元素，后 `n` 个元素为 `0` ，应忽略。`nums2` 的长度为 `n` 。

**示例 1：**

> **输入：** nums1 = [1,2,3,0,0,0], m = 3, nums2 = [2,5,6], n = 3  
> **输出：** [1,2,2,3,5,6]  
> **解释：** 需要合并 [1,2,3] 和 [2,5,6] 。  
> 合并结果是 [_**1** _,_**2** _,2,_**3** _,5,6] ，其中斜体加粗标注的为 nums1 中的元素。  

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

时间复杂度：O(m + n)  
空间复杂度：O(1)  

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
