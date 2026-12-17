# 分治

## [23.合并 K 个升序链表](https://leetcode.cn/problems/merge-k-sorted-lists)

难度: 🔴 Hard ⭐️⭐️⭐️⭐️

给你一个链表数组，每个链表都已经按升序排列。

请你将所有链表合并到一个升序链表中，返回合并后的链表。

**解法一** 顺序合并

两两合并，按顺序合并。*注意不能排序，否则会超时*

时间复杂度：O($k^2n$)  
空间复杂度：O(1)  

<details>
<summary>顺序合并</summary>

```java
class Solution {

    public ListNode mergeKLists(ListNode[] lists) {
        ListNode head = null;
        for (int i = 0; i < lists.length; i++) {
            head = mergeLists(head, lists[i]);
        }
        return head;
    }

    private ListNode mergeLists(ListNode list1, ListNode list2) {
        if (list1 == null) {
            return list2;
        }
        if (list2 == null) {
            return list1;
        }
        ListNode dummy = new ListNode(-1);
        ListNode p = dummy;
        ListNode p1 = list1;
        ListNode p2 = list2;
        while (p1 != null && p2 != null) {
            if (p1.val < p2.val) {
                p.next = p1;
                p1 = p1.next;
            } else {
                p.next = p2;
                p2 = p2.next;
            }
            p = p.next;
            if (p1 == null) {
                p.next = p2;
            }
            if (p2 == null) {
                p.next = p1;
            }
        }
        return dummy.next;
    }
}
```

</details>

**解法二** 分治

将数组分成两部分，头尾排序，递归调用。

时间复杂度：O($kn\log n$)  
空间复杂度：O($\log n$)  

<details>
<summary>分治</summary>

```java
class Solution {

    public ListNode mergeKLists(ListNode[] lists) {
        return merge(lists, 0, lists.length - 1);
    }

    private ListNode merge(ListNode[] lists, int start, int end) {
        if (start == end) {
            return lists[start];
        } else if (start > end) {
            return null;
        } else {
            int mid = (end + start) >> 1;
            return mergeLists(merge(lists, start, mid), merge(lists, mid + 1, end));
        }
    }

    private ListNode mergeLists(ListNode list1, ListNode list2) {
        if (list1 == null) {
            return list2;
        }
        if (list2 == null) {
            return list1;
        }
        ListNode dummy = new ListNode(-1);
        ListNode p = dummy;
        ListNode p1 = list1;
        ListNode p2 = list2;
        while (p1 != null && p2 != null) {
            if (p1.val < p2.val) {
                p.next = p1;
                p1 = p1.next;
            } else {
                p.next = p2;
                p2 = p2.next;
            }
            p = p.next;
            if (p1 == null) {
                p.next = p2;
            }
            if (p2 == null) {
                p.next = p1;
            }
        }
        return dummy.next;
    }
}
```

</details>

**解法三** 优先级队列

将所有链表的头结点加入优先级队列中，最前面的即为最小值，每次循环，将最小值排序并将最小值的next入队，直到队列为空。

时间复杂度：O($kn\log n$)  
空间复杂度：O($k$)  

<details>
<summary>优先级队列</summary>

```java
class Solution {

    public ListNode mergeKLists(ListNode[] lists) {
        PriorityQueue<ListNode> queue = new PriorityQueue<>((ListNode n1, ListNode n2) -> {
            return n1.val - n2.val;
        });
        for (ListNode node : lists) {
            if (node != null) {
                queue.offer(node);
            }
        }
        ListNode head = new ListNode(-1);
        ListNode p = head;
        while (!queue.isEmpty()) {
            ListNode min = queue.poll();
            p.next = min;
            if (min.next != null) {
                queue.offer(min.next);
            }
            p = p.next;
        }
        return head.next;
    }
}
```

</details>
---

## [108. 将有序数组转换为二叉搜索树](https://leetcode.cn/problems/convert-sorted-array-to-binary-search-tree)

难度: 🟢 Easy ⭐️⭐️

给你一个整数数组 nums ，其中元素已经按 **升序** 排列，请你将其转换为一棵 **平衡** 二叉搜索树。

**示例 1：**

![1](https://assets.leetcode.com/uploads/2021/02/18/btree1.jpg)

> 输入：nums = [-10,-3,0,5,9]  
> 输出：[0,-3,9,-10,null,5]  
> 解释：[0,-10,5,null,-3,null,9] 也将被视为正确答案：  
> ![1.1](https://assets.leetcode.com/uploads/2021/02/18/btree2.jpg)

**示例 2：**

![2](https://assets.leetcode.com/uploads/2021/02/18/btree.jpg)

> 输入：nums = [1,3]  
> 输出：[3,1]  
> 解释：[1,null,3] 和 [3,1] 都是高度平衡二叉搜索树。

**提示：**

- 1 <= nums.length <= 10<sup>4</sup>
- -10<sup>4</sup> <= nums[i] <= 10<sup>4</sup>
- nums 按 严格递增 顺序排列

**解法一** 中序遍历

二叉搜索树的任意节点，左子树所有的值都比其小，右子树所有值都比其大。所以实际的思路就是不断划分子数组，每个子数组的中点是根节点，左边就是左子树，右边是右子树。

时间复杂度：O($n$)  
空间复杂度：O($\log n$)  

<details>
<summary>中序遍历</summary>

```java
class Solution {
    public TreeNode sortedArrayToBST(int[] nums) {
        return bfs(nums, 0, nums.length - 1);
    }

    private TreeNode bfs(int[] nums, int left, int right) {
        if (left > right) {
            return null;
        }
        int mid = left + (right - left) / 2;
        TreeNode node = new TreeNode(nums[mid]);
        node.left = bfs(nums, left, mid - 1);
        node.right = bfs(nums, mid + 1, right);
        return node;
    }
}
```

</details>
---

## [148.排序链表](https://leetcode.cn/problems/sort-list)

难度: 🟡 Medium ⭐️⭐️⭐️

给你链表的头结点 `head` ，请将其按 **升序** 排列并返回 **排序后的链表** 。

**示例 1：**

![1](https://assets.leetcode.com/uploads/2020/09/14/sort_list_1.jpg)

> 输入：head = [4,2,1,3]  
> 输出：[1,2,3,4]  

**示例 2：**

![2](https://assets.leetcode.com/uploads/2020/09/14/sort_list_2.jpg)

> 输入：head = [-1,5,3,4,0]  
> 输出：[-1,0,3,4,5]  

**示例 3：**

> 输入：head = []  
> 输出：[]  

**提示：**

- 链表中节点的数目在范围 [0, 5 * 10<sup>4</sup>] 内
- -10<sup>5</sup> <= Node.val <= 10<sup>5</sup>

进阶：你可以在 O(n log n) 时间复杂度和常数级空间复杂度下，对链表进行排序吗？

**解法一** 转数组

链表排序的难点在于不能找到前序节点。所以转成数组排序。

**解法二** 归并排序

先用快慢指针找到链表的中点，将链表断成 2 条链表，分别对两条链表进行排序，然后再用合并两个有序链表的解法来合并左右两边的两条链表。

时间复杂度：O($n \log n$)  
空间复杂度：O($\log n$)，空间复杂度来自于递归

<details>
<summary>归并排序</summary>

```java
class Solution {
    public ListNode sortList(ListNode head) {
        if (head == null || head.next == null) {
            return head;
        }
        ListNode slow = head;
        ListNode fast = head;
        while (fast.next != null && fast.next.next != null) {
            slow = slow.next;
            fast = fast.next.next;
        }
        return slow;
    }

    private ListNode merge(ListNode l1, ListNode l2) {
        ListNode pre = null;
        ListNode p = null;
        while (l1 != null && l2 != null) {
            ListNode next = null;
            if (l1.val < l2.val) {
                next = l1;
                l1 = l1.next;
            } else {
                next = l2;
                l2 = l2.next;
            }
            if (p == null) {
                pre = next;
                p = next;
            } else {
                p.next = next;
                p = next;
            }
        }
        p.next = (l1 != null ? l1 : l2);
        return pre;
    }
}
```

</details>
---

## [427. 建立四叉树](https://leetcode.cn/problems/construct-quad-tree)

难度: 🟡 Medium ⭐⭐⭐

给你一个 `n * n` 矩阵 `grid` ，矩阵由若干 `0` 和 `1` 组成。请你用四叉树表示该矩阵 `grid` 。

你需要返回能表示矩阵 `grid` 的 四叉树 的根结点。

四叉树数据结构中，每个内部节点只有四个子节点。此外，每个节点都有两个属性：

- `val`：储存叶子结点所代表的区域的值。1 对应 **True**，0 对应 **False**。注意，当 `isLeaf` 为 **False** 时，你可以把 **True** 或者 **False** 赋值给节点，两种值都会被判题机制 **接受** 。
- `isLeaf`: 当这个节点是一个叶子结点时为 **True**，如果它有 4 个子节点则为 **False** 。

>
```java
class Node {  
    public boolean val;  
    public boolean isLeaf;  
    public Node topLeft;  
    public Node topRight;  
    public Node bottomLeft;  
    public Node bottomRight;  
}
```
>

我们可以按以下步骤为二维区域构建四叉树：

1. 如果当前网格的值相同（即，全为 `0` 或者全为 `1`），将 `isLeaf` 设为 True ，将 `val` 设为网格相应的值，并将四个子节点都设为 Null 然后停止。
2. 如果当前网格的值不同，将 `isLeaf` 设为 False， 将 `val` 设为任意值，然后如下图所示，将当前网格划分为四个子网格。
3. 使用适当的子网格递归每个子节点。

![图片](https://pic.leetcode.cn/1776133572-twFsfh-image.png)

如果你想了解更多关于四叉树的内容，可以参考 [百科](https://baike.baidu.com/item/%E5%9B%9B%E5%8F%89%E6%A0%91) 。

**四叉树格式：**

你不需要阅读本节来解决这个问题。只有当你想了解输出格式时才会这样做。输出为使用层序遍历后四叉树的序列化形式，其中 `null` 表示路径终止符，其下面不存在节点。

它与二叉树的序列化非常相似。唯一的区别是节点以列表形式表示 `[isLeaf, val]` 。

如果 `isLeaf` 或者 `val` 的值为 True ，则表示它在列表 `[isLeaf, val]` 中的值为 **1** ；如果 `isLeaf` 或者 `val` 的值为 False ，则表示值为 **0** 。

**示例 1：**

![图片](https://pic.leetcode.cn/1776133596-OszyMu-image.png)

> **输入：** grid = [[0,1],[1,0]]  
> **输出：** [[0,1],[1,0],[1,1],[1,1],[1,0]]  
> **解释：** 此示例的解释如下：  
> 请注意，在下面四叉树的图示中，0 表示 false，1 表示 True 。  
> ![图片](https://pic.leetcode.cn/1776133618-WezRDK-image.png)  

**示例 2：**

![图片](https://pic.leetcode.cn/1776133642-jZsQoA-image.png)

> **输入：** grid = [[1,1,1,1,0,0,0,0],[1,1,1,1,0,0,0,0],[1,1,1,1,1,1,1,1],[1,1,1,1,1,1,1,1],[1,1,1,1,0,0,0,0],[1,1,1,1,0,0,0,0],[1,1,1,1,0,0,0,0],[1,1,1,1,0,0,0,0]]  
> **输出：** [[0,1],[1,1],[0,1],[1,1],[1,0],null,null,null,null,[1,0],[1,0],[1,1],[1,1]]  
> **解释：** 网格中的所有值都不相同。我们将网格划分为四个子网格。  
> topLeft，bottomLeft 和 bottomRight 均具有相同的值。  
> topRight 具有不同的值，因此我们将其再分为 4 个子网格，这样每个子网格都具有相同的值。  
> 解释如下图所示：  
> ![图片](https://pic.leetcode.cn/1776133665-uHAjij-image.png)  

**提示：**

1. `n == grid.length == grid[i].length`
2. `n == 2<sup>x</sup>` 其中 `0 <= x <= 6`

**解法一** 递归

不断划分比较，如果正方形区域内所有值相同，直接创建根节点，叶子节点都是空。如果正方形区域内有不一样的值，把正方形划成 4 个区域进行递归，放到叶子节点上。

时间复杂度：O($n^2$)  
空间复杂度：O($n^2$)  

<details>
<summary>分治</summary>

```java
class Solution {
    public Node construct(int[][] grid) {
        return dfs(grid, 0, 0, grid.length, grid.length);
    }

    private Node dfs(int[][] grid, int x1, int y1, int x2, int y2) {
        boolean same = grid[x1][y1] == grid[x2 - 1][y2 - 1];

        if (same) {
            l:for (int i = x1; i < x2; i++) {
                for (int j = y1; j < y2; j++) {
                    if (grid[i][j] != grid[x1][y1]) {
                        same = false;
                        break l;
                    }
                }
            }
        }
        if (same) {
            return new Node(grid[x1][y1] == 1, true);
        } else {
            int x = x1 + (x2 - x1) / 2;
            int y = y1 + (y2 - y1) / 2;
            return new Node(
                false,
                false,
                dfs(grid, x1, y1, x, y),
                dfs(grid, x1, y, x, y2),
                dfs(grid, x, y1, x2, y),
                dfs(grid, x, y, x2, y2)
            );
        }
    }
}
```

</details>
