# Offline signed join replay source kit

This source-only archive contains the isolated native Frege multiset algebra,
the bounded replay CLI, their native controls and independent process oracle.
It is not the full Plinth SQL server, and does not include the third-party
compiler binary, database, network service, or generated build outputs.

## Run from an extracted directory

Use JDK 8 and Python 3. The pinned compiler already present in the Plinth
repository at `lib/frege3.24.405.jar` is identified by Git blob SHA-1
`677bcfc64bcea1f3a45fcf9effdd6c660e60d871`. Keep the compiler file separately;
the verifier checks its exact identity before executing it.

```sh
python3 scripts/verify_join_source.py /absolute/path/to/frege3.24.405.jar
python3 scripts/package_join_source.py /tmp/plinth-join-source.tar
```

The verifier checks the exact archive manifest, compiles the native controls
into a fresh temporary directory, runs them, and compares 80 actual JVM CLI
sessions across five moduli against an independent complete bag-product
model. Five malformed modulus inputs must fail without emitting a receipt.

To run a custom local replay from an extracted source directory:

```sh
jar=/absolute/path/to/frege3.24.405.jar
build=$(mktemp -d)
java -cp "$jar" frege.compiler.Main -make -d "$build" -sp src/main/frege -fp "$build" src/main/frege/org/plinth/diff/JoinReplayCLI.fr
java -cp "$jar:$build" org.plinth.diff.JoinReplayCLI --modulus 7 1 -4 2 1 -1 3
java -cp "$jar:$build" org.plinth.diff.JoinReplayCLI --distinct --modulus 7 1 -4 2 1 -1 3
rm -r "$build"
```

The CLI supports integer moduli 1 through 64. Join values are sums of matching
input values, and group keys are nonnegative remainders. Weighted grouping
sums signed multiplicities, while distinct grouping counts each positive
projected value once. The example yields join value -5, group 2 with weight
6 in weighted mode and count 1 in distinct mode.

The archive is deterministic: exact file set, normalized modes and timestamps,
SHA-256 per file, no generated artifacts. Repack an extracted verified copy
to obtain identical archive bytes. Hosted CI performs this comparison before
running the isolated source. The compiler remains external to this source kit.
