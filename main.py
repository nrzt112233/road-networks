"""Fastest Python shortest paths over many road maps.

Reads one test case (T maps) and writes, per map, the number of nodes
reachable from any hub and the sum of their shortest distances.

Method: one multi-source Dijkstra per map, over all hubs at once.
Edges are packed into single ints, sorted (which also groups parallel
roads so only the shortest of each pair survives), then laid out as a
flat CSR adjacency. Heap entries are packed as one int, distance * 8192
+ node (N <= 5000 < 8192), so the heap compares plain ints.
Only the standard library is used; heapq is the one import with a
measurable cost and it is small.
"""

import os
import sys
from heapq import heappop, heappush

INF = 1 << 62


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    in_name = None
    for name in os.listdir(in_dir):
        if name.endswith(".in"):
            in_name = name
            break
    in_path = os.path.join(in_dir, in_name)
    out_path = os.path.join(out_dir, in_name[:-3] + ".out")

    with open(in_path, "rb") as f:
        nums = list(map(int, f.read().split()))

    p = 0
    t = nums[0]
    p = 1
    out_lines = []
    append_line = out_lines.append

    for _ in range(t):
        n = nums[p]
        m = nums[p + 1]
        s = nums[p + 2]
        p += 3
        hubs = nums[p:p + s]
        p += s

        if m:
            e3 = nums[p:p + 3 * m]
            p += 3 * m
            # Pack each road as one int: u in the top bits, then v, then w.
            # u, v < 8192 (13 bits), w < 2**20, so the sort orders by
            # (u, v, w): parallel roads group together, shortest first.
            edges = [(u << 33) | (v << 20) | w
                     for u, v, w in zip(e3[0::3], e3[1::3], e3[2::3])]
            edges.sort()
            # Deduplicate parallel roads (keep the shortest) and build
            # the CSR adjacency in the same pass.
            offs = [0] * (n + 1)
            to = []
            wg = []
            to_append = to.append
            wg_append = wg.append
            prev_uv = -1
            cur_u = -1
            for e in edges:
                uv = e >> 20
                if uv == prev_uv:
                    continue
                prev_uv = uv
                u = uv >> 13
                if u != cur_u:
                    nxt = len(to)
                    for k in range(cur_u + 1, u + 1):
                        offs[k] = nxt
                    cur_u = u
                to_append(uv & 8191)
                wg_append(e & 0xFFFFF)
            last = len(to)
            for k in range(cur_u + 1, n + 1):
                offs[k] = last
        else:
            offs = [0] * (n + 1)
            to = wg = ()

        # Multi-source Dijkstra from all hubs at once.
        dist = [INF] * n
        heap = []
        for h in hubs:
            dist[h] = 0
            heap.append(h)
        # heap entries are node ids while distance is 0, i.e. d*8192+node.
        count = 0
        total = 0
        while heap:
            e = heappop(heap)
            d = e >> 13
            u = e & 8191
            if d != dist[u]:
                continue
            count += 1
            total += d
            base = offs[u]
            end = offs[u + 1]
            for j in range(base, end):
                v = to[j]
                nd = d + wg[j]
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd << 13) | v)

        append_line(str(count) + " " + str(total))

    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out_lines))
        f.write("\n")


if __name__ == "__main__":
    main()
