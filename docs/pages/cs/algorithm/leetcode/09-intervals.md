# 区间

## [56. 合并区间](https://leetcode.cn/problems/merge-intervals)

难度: 🟡 Medium ⭐⭐⭐

以数组 `intervals` 表示若干个区间的集合，其中单个区间为 intervals[i] = [start<sub>i</sub>, end<sub>i</sub>] 。请你合并所有重叠的区间，并返回 _一个不重叠的区间数组，该数组需恰好覆盖输入中的所有区间_ 。

**示例 1：**

> **输入：** intervals = [[1,3],[2,6],[8,10],[15,18]]  
> **输出：** [[1,6],[8,10],[15,18]]  
> **解释：** 区间 [1,3] 和 [2,6] 重叠, 将它们合并为 [1,6].  

**示例 2：**

> **输入：** intervals = [[1,4],[4,5]]  
> **输出：** [[1,5]]  
> **解释：** 区间 [1,4] 和 [4,5] 可被视为重叠区间。  

**示例 3：**

> **输入：** intervals = [[4,7],[1,4]]  
> **输出：** [[1,7]]  
> **解释：** 区间 [1,4] 和 [4,7] 可被视为重叠区间。  

**提示：**

- `1 <= intervals.length <= 10⁴`
- `intervals[i].length == 2`
- `0 <= start<sub>i</sub> <= end<sub>i</sub> <= 10⁴`

**解法一** 左值排序

对区间按左值排序，在循环中区间有重叠时合并，右值取最大值，没有重叠时，不合并。

时间复杂度：O($n \log n$)  
空间复杂度：O($\log n$)  

<details>
<summary>左值排序</summary>

```java
class Solution {
    public int[][] merge(int[][] intervals) {
        Arrays.sort(intervals, (int[] a, int[] b) -> {
            if (a[0] == b[0]) {
                return Integer.compare(a[1], b[1]);
            } else {
                return Integer.compare(a[0], b[0]);
            }
        });
        List<int[]> list = new ArrayList<>();
        int start = intervals[0][0];
        int end = intervals[0][0];
        for (int[] interval: intervals) {
            if (interval[0] > end) {
                list.add(new int[] {start, end});
                start = interval[0];
                end = interval[1];
            } else {
                end = Math.max(end, interval[1]);
            }
        }
        list.add(new int[] {start, end});
        return list.toArray(new int[list.size()][2]);
    }
}
```

</details>
---

## [57. 插入区间](https://leetcode.cn/problems/insert-interval)

难度: 🟡 Medium ⭐⭐⭐

给你一个 **无重叠的** ，按照区间起始端点排序的区间列表 `intervals`，其中 intervals[i] = [start<sub>i</sub>, end<sub>i</sub>] 表示第 `i` 个区间的开始和结束，并且 `intervals` 按照 start<sub>i</sub> 升序排列。同样给定一个区间 `newInterval = [start, end]` 表示另一个区间的开始和结束。

如果两个区间 **至少** 共享一个点，则认为它们是重叠的。

在 `intervals` 中插入区间 `newInterval`，使得 `intervals` 依然按照 start<sub>i</sub> 升序排列，且区间之间不重叠（如果有必要的话，可以合并区间）。

返回插入之后的 `intervals`。

**注意** 你不需要原地修改 `intervals`。你可以创建一个新数组然后返回它。

**示例 1：**

> **输入：** intervals = [[1,3],[6,9]], newInterval = [2,5]  
> **输出：** [[1,5],[6,9]]  

**示例 2：**

> **输入：** intervals = [[1,2],[3,5],[6,7],[8,10],[12,16]], newInterval = [4,8]  
> **输出：** [[1,2],[3,10],[12,16]]  
> **解释：** 这是因为新的区间 [4,8] 与 [3,5],[6,7],[8,10] 重叠。  

**提示：**

- `0 <= intervals.length <= 10⁴`
- `intervals[i].length == 2`
- `0 <= start<sub>i</sub> <= end<sub>i</sub> <= 10⁵`
- `intervals` 根据 `start<sub>i</sub>` 按 **升序** 排列
- `newInterval.length == 2`
- `0 <= start <= end <= 10⁵`

**解法一** 三段模拟

第一段，找到所有与 newInterval 不相交的区间，直接加入结果，判断条件 `intervals[i][1] < newInterval[0]`；  
第二段，确定新区间的左右端点，中间的都可能被合并，只需要更新左右端点最终插入新区间即可，判断条件 `intervals[i][1] <= newInterval[1]`；  
第三段，剩余的区间，直接加入结果；

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>三段模拟</summary>

```java
class Solution {
    public int[][] insert(int[][] intervals, int[] newInterval) {
        // ===  ========  ===== === 
        //       =====
        List<int[]> list = new ArrayList<>();
        int index = 0;
        while(index < intervals.length && intervals[index][1] < newInterval[0]) {
            list.add(intervals[index++]);
        }

        while (index < intervals.length && intervals[index][0] <= newInterval[1]) {
            newInterval[0] = Math.min(intervals[index][0], newInterval[0]);
            newInterval[1] = Math.max(intervals[index][1], newInterval[1]);
            index++;
        }
        list.add(newInterval);

        while (index < intervals.length) {
            list.add(intervals[index++]);
        }
        return list.toArray(new int[list.size()][2]);
    }
}
```

</details>
---

## [228. 汇总区间](https://leetcode.cn/problems/summary-ranges)

难度: 🟢 Easy ⭐

给定一个 **无重复元素** 的 **有序** 整数数组 `nums` 。

区间 `[a,b]` 是从 `a` 到 `b`（包含）的所有整数的集合。

返回 _**恰好覆盖数组中所有数字** 的 **最小有序** 区间范围列表_ 。也就是说，`nums` 的每个元素都恰好被某个区间范围所覆盖，并且不存在属于某个区间但不属于 `nums` 的数字 `x` 。

列表中的每个区间范围 `[a,b]` 应该按如下格式输出：

- `"a->b"` ，如果 `a != b`
- `"a"` ，如果 `a == b`

**示例 1：**

> **输入：** nums = [0,1,2,4,5,7]  
> **输出：** ["0->2","4->5","7"]  
> **解释：** 区间范围是：  
> [0,2] --> "0->2"  
> [4,5] --> "4->5"  
> [7,7] --> "7"  

**示例 2：**

> **输入：** nums = [0,2,3,4,6,8,9]  
> **输出：** ["0","2->4","6","8->9"]  
> **解释：** 区间范围是：  
> [0,0] --> "0"  
> [2,4] --> "2->4"  
> [6,6] --> "6"  
> [8,9] --> "8->9"  

**提示：**

- `0 <= nums.length <= 20`
- `-2³¹ <= nums[i] <= 2³¹ - 1`
- `nums` 中的所有值都 **互不相同**
- `nums` 按升序排列

**解法一** 直接遍历

本质上是找连续序列的起始点，在遍历过程中，发现连续，不断更新右端点；如果连续，直接更新到结果中。

时间复杂度：O($n$)  
空间复杂度：O($1$)  

<details>
<summary>遍历</summary>

```java
class Solution {
    public List<String> summaryRanges(int[] nums) {
        List<String> list = new ArrayList<>();
        int start = 0;
        int end = 0;
        while (end < nums.length) {
            while (end + 1 < nums.length && nums[end + 1] - nums[end] == 1) {
                end++;
            }
            list.add(start == end ? "" + nums[start] : nums[start] + "->" + nums[end]);
            end++;
            start = end;
        }
        return list;
    }
}
```

</details>
---

## [435. 无重叠区间](https://leetcode.cn/problems/non-overlapping-intervals/)

难度: 🟡 Medium ⭐️⭐️⭐️⭐️

给定一个区间的集合 `intervals` ，其中 `intervals[i] = [starti, endi]` 。返回 需要移除区间的最小数量，使剩余区间互不重叠 。

**注意** 只在一点上接触的区间是 **不重叠的**。例如 `[1, 2]` 和 `[2, 3]` 是不重叠的。

**示例 1:**

**输入:** intervals = [[1,2], [2,3], [3,4], [1,3]]
**输出:** 1
**解释:** 移除 [1,3] 后，剩下的区间没有重叠。

**示例 2:**

**输入:** intervals = [ [1,2], [1,2], [1,2] ]
**输出:** 2
**解释:** 你需要移除两个 [1,2] 来使剩下的区间没有重叠。

**示例 3:**

**输入:** intervals = [ [1,2], [2,3] ]
**输出:** 0
**解释:** 你不需要移除任何区间，因为它们已经是无重叠的了。

**提示:**

- `1 <= intervals.length <= 105`
- `intervals[i].length == 2`
- `-5 * 104 <= starti < endi <= 5 * 104`

**解法一** 分组思想（贪心）

反向思考，题目中说移除最少的区间使得剩余的区间不重叠，可以转换成保留最多的区间并且区间都不重叠。

先将这些区间按区间**终点**排序，按照排序的区间终点划线，则所有的区间可以被分成N组，每组会有 1~若干个区间，由于每一组的区间必定是重叠的（终点相同），要使选中的区间都不重叠，每组至多选一个值，分 2 种情况：

1. 当前分组中，至少存在一个区间，和上一组不重叠，选择任意一个满足条件的区间即可，例如下图中的第二组；
2. 当前分组中，所有区间都和上一组重叠了，则这一组的区间都不选，例如下图中的第三组；

```text
    
    第一组：
        ====== ✅
           ===
            == 
      ========
    
    第二组：
          ========= ❌                  
    =============== ❌
                === ✅
                 ==
    
    第三组：
                 ====== ❌
            =========== ❌

                ...

    第 N 组：
                          ========= ✅                 
              =====================
                                ===

```

遍历完所有的区间之后，每一组选中的区间记个数，就是可以保留的最大区间数了。

那么，如何定义每一组呢？我们选定排序的区间的右值作为组的分割线，用right来标记当前遍历的组的右边界，初始值就是第一组的区间终点，即 `intervals[0][1]`。遍历过程中，找到满足条件的区间后，选中它（保留区间数加一），右边界移动到下一组。

时间和空间复杂度都来自于排序。

时间复杂度：O($n\log n$)  
空间复杂度：O($\log n$)  

<details>
<summary>贪心</summary>

```java
class Solution {

    public int eraseOverlapIntervals(int[][] intervals) {
        Arrays.sort(intervals, (int[] a, int[] b) -> {
            return a[1] - b[1];
        });
        int right = intervals[0][1];
        int keep = 1;
        for (int[] interval : intervals) {
            if (interval[0] >= right) {
                keep++;
                right = interval[1];
            }
        }
        return intervals.length - keep;
    }
}
```

</details>
---

## [452. 用最少数量的箭引爆气球](https://leetcode.cn/problems/minimum-number-of-arrows-to-burst-balloons)

难度: 🟡 Medium ⭐⭐⭐

有一些球形气球贴在一堵用 XY 平面表示的墙面上。墙面上的气球记录在整数数组 `points` ，其中`points[i] = [x<sub>start</sub>, x<sub>end</sub>]` 表示水平直径在 `x<sub>start</sub>` 和 `x<sub>end</sub>`之间的气球。你不知道气球的确切 y 坐标。

一支弓箭可以沿着 x 轴从不同点 **完全垂直** 地射出。在坐标 `x` 处射出一支箭，若有一个气球的直径的开始和结束坐标为 `x<sub>start</sub>`<sub>，</sub>`x<sub>end</sub>`<sub>，</sub> 且满足 `x<sub>start</sub> ≤ x ≤ x<sub>end</sub>`<sub>，</sub>则该气球会被 **引爆**<sub>。</sub>可以射出的弓箭的数量 **没有限制** 。 弓箭一旦被射出之后，可以无限地前进。

给你一个数组 `points` ，_返回引爆所有气球所必须射出的 **最小** 弓箭数_ 。

**示例 1：**

> **输入：** points = [[10,16],[2,8],[1,6],[7,12]]  
> **输出：** 2  
> **解释：** 气球可以用2支箭来爆破:  
> -在x = 6处射出箭，击破气球[2,8]和[1,6]。  
> -在x = 11处发射箭，击破气球[10,16]和[7,12]。  

**示例 2：**

> **输入：** points = [[1,2], [3,4], [5,6], [7,8]]  
> **输出：** 4  
> **解释：** 每个气球需要射出一支箭，总共需要4支箭。  

**示例 3：**

> **输入：** points = [[1,2], [2,3], [3,4], [4,5]]  
> **输出：** 2  
> 解释：气球可以用2支箭来爆破:  
>
> - 在x = 2处发射箭，击破气球[1,2]和[2,3]。  
> - 在x = 4处射出箭，击破气球[3,4]和[4,5]。  

**提示:**

- `1 <= points.length <= 10⁵`
- `points[i].length == 2`
- -2³¹ <= x<sub>start</sub> < x<sub>end</sub> <= 2³¹ - 1

**解法一** 贪心 + 排序

按区间右端点排序，每次箭都射在区间右端点上，记录上次射箭的位置。遍历过程中，如果发现某个区间的左端点在上一支箭的右边，说明上一只箭无法命中当前的气球，需要再射一支，更新箭的位置。

时间复杂度：O($n\log n$)  
空间复杂度：O($\log n$)  

<details>
<summary>代码</summary>

```java
class Solution {
    public int findMinArrowShots(int[][] points) {
        Arrays.sort(points, (int[] a, int[] b) -> Integer.compare(a[1], b[1]));
        
        int arrows = 1;
        int pos = points[0][1];
        for (int i = 1; i < points.length; i++) {
            if (points[i][0] > pos) {
                arrows++;
                pos = points[i][1];
            }
        }
        return arrows;
    }
}
```

</details>
