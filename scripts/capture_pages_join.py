"""Capture bounded signed join traces from the native Frege CLI, verified by full recomputation."""
import collections, json, os, pathlib, subprocess, sys

SCENARIOS = {
    "both-sides": [[1,2,3,1,4,2], [1,2,-1,1,5,1], [1,2,-2,1,4,-2], [1,0,0,1,5,-1]],
    "no-match-to-match": [[1,3,2,2,4,1], [2,7,1,1,8,2], [2,7,-1,2,4,-1], [1,3,-2,1,8,-2]],
    "signed-and-parity": [[-1,-4,2,-1,1,-3], [-1,-2,1,-1,3,3], [-1,-4,-2,-1,1,3], [-1,-2,-1,-1,3,-3]],
}
def nonzero(counter):
    return {k:v for k,v in sorted(counter.items()) if v}
def diff(before, after):
    return nonzero({k:after.get(k,0)-before.get(k,0) for k in before.keys()|after.keys()})
def oracle(batches):
    left,right=collections.Counter(),collections.Counter()
    prev_join,prev_group={},{}
    results=[]
    for i,(lk,lv,lw,rk,rv,rw) in enumerate(batches,1):
        left[lk,lv]+=lw; right[rk,rv]+=rw
        join,group=collections.Counter(),collections.Counter()
        for (a,v),w in left.items():
            for (b,u),z in right.items():
                if a==b:
                    join[v+u]+=w*z
                    group[(v+u)%2]+=w*z
        join,group=nonzero(join),nonzero(group)
        results.append({"step":i,"join_delta":diff(prev_join,join),"join_snapshot":join,
                        "group_delta":diff(prev_group,group),"group_snapshot":group})
        prev_join,prev_group=join,group
    return results
def parse(stdout):
    lines=stdout.splitlines()
    if not lines or lines[0]!="plinth-join-replay-v1": raise ValueError("wrong native format")
    rows=[]
    for line in lines[1:]:
        fields=dict(x.split("=",1) for x in line.split())
        if set(fields)!={"step","join_delta","join_snapshot","group_delta","group_snapshot"}:
            raise ValueError("unexpected receipt fields")
        row={"step":int(fields.pop("step"))}
        for key,raw in fields.items():
            pairs=[] if raw=="-" else [tuple(map(int,p.split(":"))) for p in raw.split(",")]
            if len(dict(pairs))!=len(pairs) or pairs!=sorted(pairs) or any(not w for _,w in pairs):
                raise ValueError("noncanonical entries")
            row[key]=dict(pairs)
        rows.append(row)
    return rows
def main():
    source, target, classpath=sys.argv[1:]
    output={"schema":"plinth-join-replay-pages-v1","source":source,"scenarios":[]}
    for name,batches in SCENARIOS.items():
        args=[str(x) for batch in batches for x in batch]
        result=subprocess.run(["java","-cp",classpath,"org.plinth.diff.JoinReplayCLI",*args],
                              check=True,capture_output=True,text=True,timeout=15)
        actual=parse(result.stdout)
        if actual!=oracle(batches): raise AssertionError((name,actual,oracle(batches)))
        output["scenarios"].append({"id":name,"batches":batches,"steps":actual})
    pathlib.Path(target).write_text(json.dumps(output,indent=2,sort_keys=True)+"\n")
if __name__=="__main__": main()
