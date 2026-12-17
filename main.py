"""Futoshiki Blitz solver: bitmask domains, propagated closure, MRV search.

Scoring is least CPU time among entries that pass every hidden test, so
the design is driven by measured node counts on self-generated
minimal-clue puzzles (random Latin square, neighbouring inequalities,
clues removed while the solution stays unique -- the same recipe the
brief describes for the hidden tests):

- Each cell's candidates are one small int bitmask (bit v-1 = value v);
  a puzzle state is a flat list of at most 64 ints, copied per branch.
- One closure routine runs three deduction rules to a fixed point:
    * a singleton cell removes its value from its row/column peers;
    * an inequality a < b trims a below b's largest remaining value and
      b above a's smallest -- full arc consistency for a strict
      inequality, so bounds travel through chains of empty cells;
    * hidden singles: a value that fits in only one cell of a row or
      column is forced there (found with a once/twice bit trick per
      unit).  This rule is the big one: on the generated set it cut
      search nodes roughly tenfold versus singleton+inequality
      propagation alone, because minimal-clue grids are decided mostly
      by where each value can still go, not by filled cells.
  The closure is queue-driven with per-cell work flags (peer sweep only
  on becoming a singleton, inequality sweep only when a bound moved)
  and rescans only rows/columns whose cells changed, never the grid.
- Branching: fewest candidates first (MRV), ties broken by dynamic
  degree -- undecided peers plus twice the undecided inequality
  neighbours -- and values tried most-constraining first, weighted by
  how few alternatives each peer holding that value has left.  On the
  generated set this ordering roughly halved nodes again versus
  smallest-value-first.  Every puzzle has exactly one solution, so the
  first complete grid found is the answer.
- I/O is one C-level map(int, ...) parse and one joined output string.
  Input/output directories come from MAKEFUN_INPUT_DIR /
  MAKEFUN_OUTPUT_DIR when grade-local sets them, else /input, /output.
"""

import os

# Per-size tables: (peers, units, dirty_bits).  peers[i] = row/column
# peers of cell i; units = the 2n rows then columns; dirty_bits[i] marks
# cell i's row and column in a 2n-bit mask for hidden-single rescans.
_TABLES = {}


def tables_for(n):
    tables = _TABLES.get(n)
    if tables is None:
        peers = []
        for r in range(n):
            for c in range(n):
                cell = [r * n + cc for cc in range(n) if cc != c]
                cell += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(cell))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        dirty_bits = [
            (1 << r) | (1 << (n + c)) for r in range(n) for c in range(n)
        ]
        tables = (tuple(peers), tuple(units), dirty_bits)
        _TABLES[n] = tables
    return tables


def close(dom, seeds, n, peers, units, dirty_bits, ineq, full, all_dirty):
    """Propagate `dom` in place to a fixed point; False on contradiction.

    `seeds` are (cell, flags) pairs whose masks just shrank: flag 1 runs
    the singleton peer sweep, flag 2 the inequality bound sweep.
    """
    queue = []
    queued = bytearray(n * n)
    dirty = (1 << (2 * n)) - 1 if all_dirty else 0
    for i, flags in seeds:
        dirty |= dirty_bits[i]
        if queued[i] & flags != flags:
            queued[i] |= flags
            queue.append(i)
    while True:
        head = 0
        while head < len(queue):
            i = queue[head]
            head += 1
            flags = queued[i]
            queued[i] = 0
            mask = dom[i]
            if flags & 1 and mask & (mask - 1) == 0:
                drop = ~mask
                for j in peers[i]:
                    old = dom[j]
                    new = old & drop
                    if new != old:
                        if new == 0:
                            return False
                        dom[j] = new
                        dirty |= dirty_bits[j]
                        work = 1 if new & (new - 1) == 0 else 0
                        if (old & -old) != (new & -new) or (
                            old.bit_length() != new.bit_length()
                        ):
                            work |= 2
                        if work and queued[j] & work != work:
                            queued[j] |= work
                            queue.append(j)
            if flags & 2:
                for j, kind in ineq[i]:
                    old = dom[j]
                    if kind == 0:
                        # i < j: j must exceed i's smallest value left.
                        smallest = (mask & -mask).bit_length()
                        new = old & (full ^ ((1 << smallest) - 1))
                    else:
                        # i > j: j must stay below i's largest value.
                        new = old & ((1 << (mask.bit_length() - 1)) - 1)
                    if new != old:
                        if new == 0:
                            return False
                        dom[j] = new
                        dirty |= dirty_bits[j]
                        work = 3 if new & (new - 1) == 0 else 2
                        if queued[j] & work != work:
                            queued[j] |= work
                            queue.append(j)
        # Hidden singles, only in rows/columns that changed.
        forced = []
        pending = dirty
        while pending:
            low = pending & -pending
            unit = units[low.bit_length() - 1]
            pending ^= low
            once = 0
            twice = 0
            union = 0
            for i in unit:
                mask = dom[i]
                union |= mask
                twice |= once & mask
                once = (once | mask) & ~twice
            if union != full:
                return False
            while once:
                bit = once & -once
                once ^= bit
                for i in unit:
                    if dom[i] & bit:
                        if dom[i] != bit:
                            forced.append((i, bit))
                        break
        if not forced:
            return True
        dirty = 0
        queue = []
        for i, bit in forced:
            if dom[i] & bit == 0:
                return False
            if dom[i] != bit:
                dom[i] = bit
                dirty |= dirty_bits[i]
                if queued[i] != 3:
                    queued[i] = 3
                    queue.append(i)


def solve(n, givens, inequalities):
    """Return the solved grid as a flat list of values 1..n."""
    full = (1 << n) - 1
    peers, units, dirty_bits = tables_for(n)
    dom = [full] * (n * n)
    seeds = []
    for i, value in enumerate(givens):
        if value:
            dom[i] = 1 << (value - 1)
            seeds.append((i, 3))
    adjacency = [[] for _ in range(n * n)]
    for a, b in inequalities:
        adjacency[a].append((b, 0))
        adjacency[b].append((a, 1))
        seeds.append((a, 2))
        seeds.append((b, 2))
    ineq = [tuple(items) for items in adjacency]

    if not close(dom, seeds, n, peers, units, dirty_bits, ineq, full, True):
        return None

    stack = [dom]
    while stack:
        dom = stack.pop()
        undecided = bytearray(n * n)
        candidates = []
        for i, mask in enumerate(dom):
            count = mask.bit_count()
            if count > 1:
                undecided[i] = 1
                candidates.append((count, i))
        if not candidates:
            return [mask.bit_length() for mask in dom]
        fewest = min(count for count, _ in candidates)
        branch = -1
        best_degree = -1
        for count, i in candidates:
            if count != fewest:
                continue
            degree = sum(undecided[j] for j in peers[i])
            degree += 2 * sum(undecided[j] for j, _ in ineq[i])
            if degree > best_degree:
                best_degree = degree
                branch = i
        mask = dom[branch]
        values = []
        while mask:
            bit = mask & -mask
            values.append(bit)
            mask ^= bit

        def constraining(bit, dom=dom, branch=branch):
            score = 0.0
            for j in peers[branch]:
                if dom[j] & bit:
                    score += 1.0 / (dom[j].bit_count() - 1 or 1)
            return -score

        values.sort(key=constraining)
        for bit in reversed(values):
            child = dom[:]
            child[branch] = bit
            if close(
                child, [(branch, 3)], n, peers, units, dirty_bits,
                ineq, full, False,
            ):
                stack.append(child)
    return None


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    name = sorted(names)[0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        numbers = list(map(int, handle.read().split()))

    pos = 1
    lines = []
    for _ in range(numbers[0]):
        n = numbers[pos]
        k = numbers[pos + 1]
        pos += 2
        givens = numbers[pos:pos + n * n]
        pos += n * n
        inequalities = []
        for _ in range(k):
            r1, c1, r2, c2 = numbers[pos:pos + 4]
            pos += 4
            inequalities.append((r1 * n + c1, r2 * n + c2))
        grid = solve(n, givens, inequalities)
        for r in range(n):
            lines.append(" ".join(map(str, grid[r * n:(r + 1) * n])))

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, name[:-3] + ".out"), "w") as handle:
        handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
