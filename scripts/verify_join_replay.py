"""Independent process acceptance for the isolated native Frege replay."""
from collections import defaultdict
import random
import subprocess
import sys

def canonical(values):
    return {key: value for key, value in values.items() if value}

def difference(before, after):
    return canonical({k: after.get(k, 0) - before.get(k, 0)
                      for k in before.keys() | after.keys()})

def render(values):
    return ",".join(f"{k}:{values[k]}" for k in sorted(values)) or "-"

def expected(batches, modulus, distinct):
    # Re-enumerate the complete bag product after every batch, without using
    # either incremental relation operators or the production capture parser.
    header = "plinth-distinct-join-replay" if distinct else "plinth-join-replay"
    lines = [f"{header}-v2 modulus={modulus}"]
    left, right = defaultdict(int), defaultdict(int)
    old_join, old_group = {}, {}
    for i, (lk, lv, lw, rk, rv, rw) in enumerate(batches, 1):
        left[lk, lv] += lw
        right[rk, rv] += rw
        join = defaultdict(int)
        for (key_l, value_l), weight_l in left.items():
            for (key_r, value_r), weight_r in right.items():
                if key_l == key_r:
                    join[value_l + value_r] += weight_l * weight_r
        join = canonical(join)
        group = defaultdict(int)
        for value, weight in join.items():
            group[value % modulus] += int(weight > 0) if distinct else weight
        group = canonical(group)
        lines.append(f"step={i} join_delta={render(difference(old_join, join))}"
                     f" join_snapshot={render(join)} group_delta={render(difference(old_group, group))}"
                     f" group_snapshot={render(group)}")
        old_join, old_group = join, group
    return "\n".join(lines) + "\n"

def main():
    command = ["java", "-cp", sys.argv[1], "org.plinth.diff.JoinReplayCLI"]
    rng = random.Random(173)
    sessions = [
        [(1, -4, 2, 1, -1, 3), (1, -4, -3, 1, -1, 0),
         (1, -4, 1, 1, -1, 0), (1, -4, 3, 1, -1, 0)],
        [(1000, -1000, 1000000, 1000, 1000, -1000000),
         (1000, -1000, -1000000, 1000, 1000, 1000000)],
    ]
    for _ in range(6):
        sessions.append([(rng.randrange(-2, 3), rng.randrange(-4, 5), rng.randrange(-3, 4),
                          rng.randrange(-2, 3), rng.randrange(-4, 5), rng.randrange(-3, 4))
                         for _ in range(16)])
    cases = steps = 0
    for modulus in (1, 2, 3, 7, 64):
        for distinct in (False, True):
            for batches in sessions:
                flags = (["--distinct"] if distinct else []) + ["--modulus", str(modulus)]
                args = flags + [str(value) for batch in batches for value in batch]
                result = subprocess.run(command + args, check=True, capture_output=True,
                                        text=True, timeout=15)
                if result.stdout != expected(batches, modulus, distinct):
                    raise AssertionError((modulus, distinct, batches, result.stdout,
                                          expected(batches, modulus, distinct)))
                cases += 1
                steps += len(batches)
    for flags in (["--modulus", "0"], ["--modulus", "65"], ["--modulus", "-1"],
                  ["--modulus", "3.5"], ["--distinct", "--modulus", "x"]):
        result = subprocess.run(command + flags + ["1", "2", "3", "1", "4", "2"],
                                capture_output=True, text=True, timeout=15)
        if result.returncode == 0 or result.stdout:
            raise AssertionError(("invalid modulus emitted receipt", flags, result.stdout))
    print(f"Native custom CLI: {cases} independent sessions, {steps} exact step receipts, 5 invalid inputs rejected")

if __name__ == "__main__":
    main()
