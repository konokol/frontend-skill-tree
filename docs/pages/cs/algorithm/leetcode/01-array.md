# 数组

## [15. 三数之和](https://leetcode.cn/problems/3sum)  

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数数组 `nums` ，判断是否存在三元组 `[nums[i]`, `nums[j]`, `nums[k]]` 满足 `i != j`、`i != k` 且 `j != k` ，同时还满足 `nums[i] + nums[j] + nums[k] == 0` 。请你返回所有和为 `0` 且不重复的三元组。

注意：答案中不可以包含重复的三元组。

**提示：**

- 3 <= nums.length <= 3000
- -10<sup>5</sup> <= nums[i] <= 10<sup>5</sup>

**解法一**：排序 + 双指针

先排序，从头遍历，跳过重复的元素，从第 `i` 个位置开始，将区间 `[i+1, nums.length - 1]` 内的问题转换成有序数组的两数之和问题，用双指针解决。

*注意*: 去重时，要在找到满足条件的数之后立刻去重，左右跳过相同的数，否则会超时。

💡：排序之后，如果发现第一个数是正数，或者第三个数是负数，也就没有比较的必要了，可以去掉大量无用的比较

时间复杂度：O($n^2$)  
空间复杂度：O($\log n$)

<details>
  <summary>双指针</summary>
  
```Java
class Solution {
    public List<List<Integer>> threeSum(int[] nums) {
        Arrays.sort(nums);
        List<List<Integer>> list = new ArrayList<>();
        for (int i = 0; i < nums.length - 1; i++) {
            if (nums[i] > 0) break; // 剪枝
            if (i > 0 && nums[i] == nums[i - 1]) continue;
            int left = i + 1;
            int right = nums.length - 1;
            if (nums[right] < 0) break; // 剪枝
            while (left < right) {
                int sum = nums[i] + nums[left] + nums[right];
                if (sum < 0) {
                    left++;
                } else if (sum > 0) {
                    right--;
                } else {
                    list.add(Arrays.asList(nums[i], nums[left], nums[right]));
                    do { left++; } while(left < right && nums[left] == nums[left - 1]);
                    do { right--; } while(left < right && nums[right] == nums[right + 1]);
                }
            }
        }
        return list;
    }
}
```

</details>
---

## [33. 搜索旋转排序数组](https://leetcode.cn/problems/search-in-rotated-sorted-array)

难度: 🟡 Medium ⭐️⭐️⭐️

整数数组 `nums` 按升序排列，数组中的值 **互不相同** 。

在传递给函数之前，`nums` 在预先未知的某个下标 k（0 <= k < nums.length）上进行了 向左旋转，使数组变为 `[nums[k], nums[k+1], ..., nums[n-1], nums[0], nums[1], ..., nums[k-1]]`（下标 从 0 开始 计数）。例如， `[0,1,2,4,5,6,7]` 下标 `3` 上向左旋转后可能变为 `[4,5,6,7,0,1,2]` 。

给你 **旋转后** 的数组 `nums` 和一个整数 `target` ，如果 `nums` 中存在这个目标值 `target` ，则返回它的下标，否则返回 `-1` 。

你必须设计一个时间复杂度为 `O(log n)` 的算法解决此问题。

**示例 1：**

> 输入：nums = [4,5,6,7,0,1,2], target = 0  
> 输出：4

**示例 2：**

> 输入：nums = [4,5,6,7,0,1,2], target = 3  
> 输出：-1

**示例 3：**

> 输入：nums = [1], target = 0  
> 输出：-1

**提示：**

- 1 <= nums.length <= 5000
- -10<sup>4</sup> <= nums[i] <= 10<sup>4</sup>
- nums 中的每个值都 独一无二
- 题目数据保证 nums 在预先未知的某个下标上进行了旋转
- -10<sup>4</sup> <= target <= 10<sup>4</sup>

**解法一**：二分查找

二分时先找到区间的中点，左侧和右侧一个有一个是有序的，如果 `target` 落在了有序区间内，直接在有序区间内查找，如果不在，则移到非有序区间内继续二分。

时间复杂度：O($\log n$)  
空间复杂度：O($1$)  

<details>
<summary>二分查找</summary>

```java
class Solution{

    public int search(int[] nums, int target) {
        int left = 0;
        int right = nums.length - 1;
        while (left <= right) {
            int mid = left + (right - left) / 2;
            if (nums[mid] == target) {
                return mid;
            }
            if (nums[left] <= nums[mid]) {
                // 左侧有序
                if (nums[left] <= target && target < nums[mid]) {
                    right = mid - 1;
                } else {
                    left = mid + 1;
                }
            } else {
                // 右侧有序
                if (nums[mid] < target && target <= nums[right]) {
                    left = mid + 1;
                } else {
                    right = mid - 1;
                }
            }
        }
        return -1;
    }
}
```

</details>
---

## [41. 缺失的第一个正数](https://leetcode.cn/problems/first-missing-positive)

难度: 🔴 Hard ⭐⭐⭐⭐

给你一个未排序的整数数组 `nums` ，请你找出其中没有出现的最小的正整数。

 请你实现时间复杂度为 `O(n)` 并且只使用常数级别额外空间的解决方案。

**示例 1：**

> **输入：** nums = [1,2,0]  
> **输出：** 3  
> **解释：** 范围 [1,2] 中的数字都在数组中。  

**示例 2：**

> **输入：** nums = [3,4,-1,1]  
> **输出：** 2  
> **解释：** 1 在数组中，但 2 没有。  

**示例 3：**

> **输入：** nums = [7,8,9,11,12]  
> **输出：** 1  
> **解释：** 最小的正数 1 没有出现。  

**提示：**

- `1 <= nums.length <= 10⁵`
- `-2³¹ <= nums[i] <= 2³¹ - 1`

**解法一** 哈希表

[不推荐，空间复杂度为O(n)] 对于长度为 n 的数组，缺失的第一个正数一定在 [1, n+1] 范围内，用哈希表将数组中的元素存起来。遍历数组，每一个下标就是一个正数，当哈希表中不存在该下标时，下标就是缺失的第一个正数，如果循环完了每个元素都在哈希表中，那就是 1~n 都没有缺失，结果就是数组的长度加1.

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
  <summary>哈希表(空间复杂度不满足题目要求)</summary>

  ```java
    public int firstMissingPositive(int[] nums) {
        Set<Integer> set = new HashSet<>();
        for (int n : nums) {
            set.add(n);
        }
        for (int i = 1; i <= nums.length; i++) {
            if (!set.contains(i)) {
                return i;
            }
        }
        return nums.length + 1;
    }
  ```

</details>

**解法二** 标记法

通过三次遍历：

1. 先剔除所有的非正数，都改成区间外的正数，比如 `n + 1`，此时数组中所有的元素都是正数；
2. 剔除在区间内的正数，对于 `nums[i] == x`，把 `nums[abs(x)]` 改成负数，表明 `x` 出现过（注意 `x` 可能被改过，要用绝对值）；
3. 在区间内的正数都被改成负数了，第一个还是正数的下标就是那个缺失的数

![图解](https://assets.leetcode.cn/solution-static/41/41_fig1.png?x-oss-process=image%2Fformat%2Cwebp)

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>标记法</summary>

```java
class Solution {

  public int firstMissingPositive(int[] nums) {
        int n = nums.length;
        // 1. 把所有的负数都变成区间外的正数
        for (int i = 0; i < n; i++) {
            if (nums[i] <= 0) {
                nums[i] = 1 + n;
            }
        }
        // 2. 对于小于n的数，将nums[n]设置成负数，那么没有设置的数字，就是缺失的正数
        // 相当于变相建立了一个哈希表 <num, index>
        for (int i = 0; i < n; i++) {
            int num = Math.abs(nums[i]);
            if (num <= n) {
                nums[num - 1] = -Math.abs(nums[num - 1]);
            }
        }

        // 3.遍历数组，找到第一个正数，下标即为缺失的正数
        for (int i = 0; i < n; i++) {
            if (nums[i] > 0) {
                return i + 1;
            }
        }
        return n + 1;
    }
}
```

</details>

**解法三** 原地哈希

【推荐】对于长度为 `n` 的数组，缺失的第一个正数一定在 `[1, n+1]` 范围内。正确的位置上，`nums[i] = i + 1`，第一次遍历时，对其进行交换。第二次遍历时，遇到的第一个 `nums[i] != i + 1` 的值就是正确的值。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>原地哈希</summary>

```java
class Solution {
    public int firstMissingPositive(int[] nums) {
        int n = nums.length;
        for (int i = 0; i < n; ++i) {
            while (nums[i] > 0 && nums[i] <= n && nums[nums[i] - 1] != nums[i]) {
                int temp = nums[nums[i] - 1];
                nums[nums[i] - 1] = nums[i];
                nums[i] = temp;
            }
        }
        for (int i = 0; i < n; ++i) {
            if (nums[i] != i + 1) {
                return i + 1;
            }
        }
        return n + 1;
    }
}
```

</details>
---

## [88. 合并2个有序数组](https://leetcode.cn/problems/merge-sorted-array/description)

难度: 🟢 Easy ⭐️

给你两个按 非递减顺序 排列的整数数组 `nums1` 和 `nums2`，另有两个整数 `m` 和 `n` ，分别表示 `nums1` 和 `nums2` 中的元素数目。

请你 合并 `nums2` 到 `nums1` 中，使合并后的数组同样按 非递减顺序 排列。

**注意**：最终，合并后数组不应由函数返回，而是存储在数组 `nums1` 中。为了应对这种情况，`nums1` 的初始长度为 `m + n`，其中前 `m` 个元素表示应合并的元素，后 `n` 个元素为 `0` `，应忽略。nums2` 的长度为 `n` 。

**解法一** 排序法

第一次遍历把元素都移到num1的末尾，直接调用Arrays.sort(nums)排序。

时间复杂度：O($n \log n$)  
空间复杂度：O($\log n$)

<details>
  <summary>排序法</summary>
  ```java
    public void merge(int[] nums1, int m, int[] nums2, int n) {
        for (int i = 0; i < n; i++) {
            nums1[m + i] = nums2[i];
        }
        Arrays.sort(nums1);
    }
  ```
</details>

**解法二** 倒序双指针

双指针，倒序遍历，每次将较大的放入数组中。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
  <summary>倒序双指针</summary>

  ```java
    public void merge(int[] nums1, int m, int[] nums2, int n) {
        for (int i = m + n - 1; i >= 0; i--) {
            if (n == 0) {
                break;
            }
            if (m > 0 && nums1[m - 1] > nums2[n - 1]) {
                nums1[i] = nums1[m - 1];
                m--;
            } else {
                nums1[i] = nums2[n - 1];
                n--;
            }
        }
    }
  ```

</details>

---

---

## [189. 轮转数组](https://leetcode.cn/problems/rotate-array)

难度: 🟡 Medium ⭐⭐⭐

给定一个整数数组 `nums`，将数组中的元素向右轮转 `k` 个位置，其中 `k` 是非负数。

**示例 1:**

> **输入:** nums = [1,2,3,4,5,6,7], k = 3  
> **输出:** [5,6,7,1,2,3,4]  
> **解释:**  
> 向右轮转 1 步: [7,1,2,3,4,5,6]  
> 向右轮转 2 步: [6,7,1,2,3,4,5]  
> 向右轮转 3 步: [5,6,7,1,2,3,4]  

**示例 2:**

> **输入：** nums = [-1,-100,3,99], k = 2  
> **输出：** [3,99,-1,-100]  
> **解释:**  
> 向右轮转 1 步: [99,-1,-100,3]  
> 向右轮转 2 步: [3,99,-1,-100]  

**提示：**

- `1 <= nums.length <= 10⁵`
- `-2³¹ <= nums[i] <= 2³¹ - 1`
- `0 <= k <= 10⁵`

**进阶：**

- 尽可能想出更多的解决方案，至少有 **三种** 不同的方法可以解决这个问题。
- 你可以使用空间复杂度为 `O(1)` 的 **原地** 算法解决这个问题吗？

**解法一** 循环

下标每次走 `k` 步，直到走完 `n` 步。注意走到重复的位置时 `p == start`，往后多走一步，防止死循环。

时间复杂度：O($n$)  
空间复杂度：O($k$)  

<details>
<summary>循环</summary>

```java
class Solution {
    public void rotate(int[] nums, int k) {
        k = k % nums.length;
        if (k == 0) return;

        int temp = nums[0];
        int index = 0;
        int start = 0;

        for (int i = 0; i < nums.length; i++) {
            int next = (index + k) % nums.length;
            int nextValue = nums[next];
            nums[next] = temp;
            temp = nextValue;
            index = next;

            // 防止死循环
            if (index == start) {
                index++;
                temp = nums[index];
                start++;
            }
        }
    }
}
```

</details>

**解法二** 额外空间

先申请额外的空间，把后面的元素保存上。

时间复杂度：O($n$)  
空间复杂度：O($k$)  

<details>
<summary>额外空间</summary>

```java
class Solution {
    public void rotate(int[] nums, int k) {
        int n = nums.length;
        k = k % n;
        if (k == 0) return;

        int[] extra = new int[k];
        
        for (int i = 0; i < k; i++) {
            extra[i] = nums[n - k + i];
        }
        for (int i = n - 1; i >= k; i--) {
            nums[i] = nums[i - k];
        }
        for (int i = k - 1; i >= 0; i--) {
            nums[i] = extra[i];
        }
    }
}
```

</details>

也可以直接用系统的 arraycopy，直接拷贝，代码比较少。

<details>
<summary>额外空间（直接拷贝数组）</summary>

```java
class Solution {
    public void rotate(int[] nums, int k) {
        int n = nums.length;
        k = k % n;
        if (k == 0) return;

        int[] extra = new int[k];
        System.arraycopy(nums, n - k, extra, 0, k);
        System.arraycopy(nums, 0, nums, k, n - k);
        System.arraycopy(extra, 0, nums, 0, k);
    }
}
```

</details>

**解法三** 三次反转

【推荐】先将数组整体反转，再将 [0, k] 区间内的元素反转，再将 [k, n] 区间内的元素反转，正好得到结果。反转数组可以用双指针。

举例：

nums: [1, 2, 3, 4, 5, 6 ,7]，k = 3

第一次反转 0~n ：[7, 6, 5, 4, 3, 2, 1]  
第二次反转 0~k：[**5**, **6**, **7**, 4, 3, 2, 1]  
第三次反转：[5, 6, 7, **1**, **2**, **3**, **4**]  

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
  <summary>三次反转</summary>

  ```java
    public void rotate(int[] nums, int k) {
        k = k % nums.length;
        if (k == 0) return;

        reverse(nums, 0, nums.length - 1);
        reverse(nums, 0, k - 1);
        reverse(nums, k, nums.length - 1);
    }

    private void reverse(int[] nums, int start, int end) {
        while(start < end) {
            int t = nums[start];
            nums[start] = nums[end];
            nums[end] = t;
            start++;
            end--;
        }
    }
  ```

</details>
---

## [215. 数组中第 K 个最大元素](https://leetcode.cn/problems/kth-largest-element-in-an-array)

难度: 🟡 Medium ⭐️⭐️⭐️⭐️

给定整数数组 `nums` 和整数 `k`，请返回数组中第 `k` 个最大的元素。

请注意，你需要找的是数组排序后的第 `k` 个最大的元素，而不是第 `k` 个不同的元素。

你必须设计并实现时间复杂度为 O(n) 的算法解决此问题。

**示例 1:**

> 输入: [3,2,1,5,6,4], k = 2  
> 输出: 5

**示例 2:**

> 输入: [3,2,3,1,2,4,5,5,6], k = 4  
> 输出: 4

**提示：**

- 1 <= k <= nums.length <= 10<sup>5</sup>
- -10<sup>4</sup> <= nums[i] <= 10<sup>4</sup>

**解法一** 基于快排的选择方法

快排过程中对子数组划分，只递归所在的那个区域。在快速选择确定锚点时，如果数组本身是有序的，会增加很多次无用的选择，因此可以加上一个随机数来当做锚点，用来降低平均复杂度。

<details>
<summary>基于快排的选择方法</summary>

```Java
class Solution {

    private Random rand = new Random();
    
    public int findKthLargest(int[] nums, int k) {
        int n = nums.length;
        return quickSelect(nums, 0, n - 1, n - k);
    }

    private int quickSelect(int[] nums, int left, int right, int k) {
        if (left == right) {
            return nums[left];
        }
        int i = left - 1;
        int j = right + 1;
        int pos = left + rand.nextInt((right - left + 1)); // 随机化
        swap(nums, left, pos);
        int x = nums[left];
        while (i < j) {
            do { i++; } while (nums[i] < x);
            do { j--; } while (nums[j] > x);
            if (i < j) swap(nums, i, j);
        }
        if (k <= j) {
            return quickSelect(nums, left, j, k);
        } else {
            return quickSelect(nums, j + 1, right, k);
        }
    }

    private void swap(int[] nums, int x, int y) {
        int temp = nums[x];
        nums[x] = nums[y];
        nums[y] = temp;
    }
}
```

</details>
---

## [238. 除了自身以外数组的乘积](https://leetcode.cn/problems/product-of-array-except-self)

难度: 🟡 Medium ⭐⭐⭐

给你一个整数数组 `nums`，返回 数组 `answer` ，其中 `answer[i]` 等于 `nums` 中除了 `nums[i]` 之外其余各元素的乘积 。

题目数据 **保证** 数组 `nums`之中任意元素的全部前缀元素和后缀的乘积都在 **32 位** 整数范围内。

请 **不要使用除法，**且在 `O(n)` 时间复杂度内完成此题。

**示例 1:**

> **输入:** nums = [1,2,3,4]  
> **输出:** [24,12,8,6]  

**示例 2:**

> **输入:** nums = [-1,1,0,-3,3]  
> **输出:** [0,0,9,0,0]  

**提示：**

- `2 <= nums.length <= 10⁵`
- `-30 <= nums[i] <= 30`
- 输入 **保证** 数组 `answer[i]` 在 **32 位** 整数范围内

**进阶：**你可以在 `O(1)` 的额外空间复杂度内完成这个题目吗？（ 出于对空间复杂度分析的目的，输出数组 **不被视为** 额外空间。）

**解法一** 左右乘积数组

额外创建两个个数组，分别从左和右保存乘积。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
  <summary>左右数组</summary>

  ```java
  public int[] productExceptSelf(int[] nums) {
        int n = nums.length;
        int[] left = new int[n];
        int[] right = new int[n];
        left[0] = nums[0];
        right[n - 1] = nums[n - 1];
        for (int i = 1; i < n; i++) {
            left[i] = nums[i] * left[i - 1];
            right[n - i - 1] = nums[n - i - 1] * right[n - i];
        }
        int[] result = new int[n];
        for (int i = 0; i < n; i++) {
            int l = 1;
            int r = 1;
            if (i > 0) {
                l = left[i - 1];
            }
            if (i < n - 1) {
                r = right[i + 1];
            }
            result[i] = l * r;
        }
        return result;
    }
  ```

</details>

**解法二** 优化的左右乘积列表

基于解法一，直接利用结果数组。第一次遍历从左往右，第 i 个位置保存其左边元素的乘积，第二次遍历从右往左，数组中已经记录了左边元素的乘积了，第 i 个位置需要乘上右边的乘积。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>优化的左右乘积列表</summary>

```java
 class Solution {
    public int[] productExceptSelf(int[] nums) {
        int n = nums.length;
        int[] result = new int[n];
        int left = 1;
        for (int i = 0; i < n; i++) {
            result[i] = left;
            left = left * nums[i];
        }

        int right = 1;
        for (int j = n - 1; j >= 0; j--) {
            result[j] *= right;
            right = nums[j] * right;
        }
        return result;
    }
}
```

</details>
---

## [560. 和为 K 的子数组](https://leetcode.cn/problems/subarray-sum-equals-k)

难度: 🟡 Medium ⭐️⭐️⭐️

给你一个整数数组 nums 和一个整数 k ，请你统计并返回 该数组中和为 k 的子数组的个数 。

子数组是数组中元素的连续非空序列。

**示例 1：**

> 输入：nums = [1,1,1], k = 2  
> 输出：2  

**示例 2：**

> 输入：nums = [1,2,3], k = 3  
> 输出：2  

**提示：**

- 1 <= nums.length <= 2 * 10<sup>4</sup>
- -1000 <= nums[i] <= 1000
- -10<sup>7</sup> <= k <= 10<sup>7</sup>

**解法一** 穷举

双层遍历，穷举所有的组合。

时间复杂度：O($n^2$)  
空间复杂度：O($1$)  

<details>
<summary>穷举</summary>

```Java
public int subarraySum(int[] nums, int k) {
    int ret = 0;
    for (int i = 0; i < nums.length; i++) {
        int sum = 0;
        for (int j = i; j < nums.length; j++) {
            sum += nums[j];
            if (sum == k) {
                ret++;
            }
        }
    }
    return ret;
}
```

</details>

**解法二** 哈希表+前缀和  

使用哈希表，key为前缀和，value为该前缀和的数量。遍历时，同时记录前缀和为某个值的数量。

时间复杂度：O($n$)  
空间复杂度：O($n$)  

<details>
<summary>哈希表记录前缀和</summary>
  
```Java
class Solution {

    public int subarraySum(int[] nums, int k) {
        // <sum, count>
        Map<Integer, Integer> map = new HashMap<>();
        map.put(0, 1);
        int count = 0;
        int sum = 0;
        for (int i = 0; i < nums.length; i++) {
            sum += nums[i];
            if (map.containsKey(sum - k)) {
                count += map.get(sum - k);
            }
            map.put(sum, map.getOrDefault(sum, 0) + 1);
        }
        return count;
    }
}
```

</details>
---
