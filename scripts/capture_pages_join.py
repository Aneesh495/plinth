"""Capture bounded signed join traces from the native Frege CLI, verified by full recomputation."""
import collections, json, os, pathlib, subprocess, sys

SCENARIOS = {
    "both-sides": [[1,2,3,1,4,2], [1,2,-1,1,5,1], [1,2,-2,1,4,-2], [1,0,0,1,5,-1]],
    "no-match-to-match": [[1,3,2,2,4,1], [2,7,1,1,8,2], [2,7,-1,2,4,-1], [1,3,-2,1,8,-2]],
    "distinct-crossings": [[1,2,3,1,4,2], [1,2,1,1,4,0], [1,2,-5,1,4,0], [1,2,1,1,4,0], [1,2,2,1,4,0]],
    "signed-and-parity": [[-1,-4,2,-1,1,-3], [-1,-2,1,-1,3,3], [-1,-4,-2,-1,1,3], [-1,-2,-1,-1,3,-3]],
}
def nonzero(counter):
    return {k:v for k,v in sorted(counter.items()) if v}
def diff(before, after):
    return nonzero({k:after.get(k,0)-before.get(k,0) for k in before.keys()|after.keys()})
def oracle(batches, distinct=False, modulus=2):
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
        join=nonzero(join)
        for value,weight in join.items():
            group[value%modulus] += int(weight>0) if distinct else weight
        group=nonzero(group)
        results.append({"step":i,"join_delta":diff(prev_join,join),"join_snapshot":join,
                        "group_delta":diff(prev_group,group),"group_snapshot":group})
        prev_join,prev_group=join,group
    return results
def parse(stdout, distinct=False, modulus=None):
    lines=stdout.splitlines()
    prefix="plinth-distinct-join-replay" if distinct else "plinth-join-replay"
    expected=prefix+"-v1" if modulus is None else prefix+f"-v2 modulus={modulus}"
    if not lines or lines[0]!=expected: raise ValueError("wrong native format")
    rows=[]
    for line in lines[1:]:
        pairs=[x.split("=",1) for x in line.split()]
        fields=dict(pairs)
        if len(pairs)!=len(fields): raise ValueError("duplicate receipt fields")
        if set(fields)!={"step","join_delta","join_snapshot","group_delta","group_snapshot"}:
            raise ValueError("unexpected receipt fields")
        row={"step":int(fields.pop("step"))}
        if row["step"]!=len(rows)+1: raise ValueError("out-of-order receipt step")
        for key,raw in fields.items():
            pairs=[] if raw=="-" else [tuple(map(int,p.split(":"))) for p in raw.split(",")]
            if len(dict(pairs))!=len(pairs) or pairs!=sorted(pairs) or any(not w for _,w in pairs):
                raise ValueError("noncanonical entries")
            row[key]=dict(pairs)
        rows.append(row)
    return rows
def check_receipt_parser():
    valid="step=1 join_delta=6:6 join_snapshot=6:6 group_delta=0:1 group_snapshot=0:1"
    header="plinth-distinct-join-replay-v1\n"
    if parse(header+valid,True)!=[{"step":1,"join_delta":{6:6},"join_snapshot":{6:6},"group_delta":{0:1},"group_snapshot":{0:1}}]:
        raise AssertionError("canonical receipt parser rejected valid result")
    if parse("plinth-distinct-join-replay-v2 modulus=3\n"+valid,True,3)!=parse(header+valid,True):
        raise AssertionError("version-2 modulus parser changed receipt fields")
    try:
        parse("plinth-distinct-join-replay-v2 modulus=7\n"+valid,True,3)
    except ValueError:
        pass
    else:
        raise AssertionError("receipt with wrong modulus was accepted")
    malformed=[
        header+valid+" step=1",
        header+valid.replace("step=1","step=2"),
        header+valid.replace("6:6","6:0",1),
        header+valid.replace("6:6","6:6,6:7",1),
        header+valid.replace("6:6","7:1,6:6",1),
        "plinth-join-replay-v1\n"+valid,
    ]
    for receipt in malformed:
        try:
            parse(receipt,True)
        except ValueError:
            continue
        raise AssertionError("accepted invalid receipt: "+receipt)

def main():
    check_receipt_parser()
    source, target, classpath=sys.argv[1:]
    moduli=[1,2,3,7,64]
    output={"schema":"plinth-join-replay-pages-v3","source":source,"moduli":moduli,"scenarios":[]}
    for name,batches in SCENARIOS.items():
        args=[str(x) for batch in batches for x in batch]
        captured={}
        for modulus in moduli:
            modes={}
            for mode in ("weighted","distinct"):
                distinct=mode=="distinct"
                flag=["--distinct"] if distinct else []
                result=subprocess.run(["java","-cp",classpath,"org.plinth.diff.JoinReplayCLI",*flag,
                                       "--modulus",str(modulus),*args],
                                      check=True,capture_output=True,text=True,timeout=15)
                actual=parse(result.stdout,distinct,modulus)
                expected=oracle(batches,distinct,modulus)
                if actual!=expected: raise AssertionError((name,modulus,mode,actual,expected))
                modes[mode]=actual
            captured[str(modulus)]=modes
        output["scenarios"].append({"id":name,"batches":batches,"moduli":captured})
    count=sum(len(rows) for scenario in output["scenarios"]
              for modes in scenario["moduli"].values() for rows in modes.values())
    print(f"Captured {count} independently verified native Frege steps across {len(moduli)} moduli")
    pathlib.Path(target).write_text(json.dumps(output,indent=2,sort_keys=True)+"\n")
if __name__=="__main__": main()
