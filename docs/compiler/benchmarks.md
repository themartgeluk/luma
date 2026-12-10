# Benchmarks

Run `python benchmarks/compiler/run.py --iterations 50000 --samples 5` from the repository root. The harness compares one equivalent arithmetic-loop workload across the LUMA interpreter, release-native LUMA executable, Python loop and a compiled C baseline. It verifies the result before recording each sample and reports median wall-clock time. Native compilation time is reported separately. Native/C process measurements include process startup; interpreter/Python measurements run in-process, so interpret the comparison accordingly.

The benchmark does not claim coverage of functions, string manipulation or collections: those constructs are not currently supported by the native backend. Do not extrapolate this microbenchmark into general performance claims. No performance numbers are committed as universal results because CI hardware and load vary.

## Recorded CI sample (2026-12-10)

One GitHub Actions Linux x86-64 runner (Python 3.11.18), 10,000 loop iterations, median of three samples:

| Workload | Median |
| --- | ---: |
| LUMA interpreter | 19.797 ms |
| LUMA native executable (process) | 0.500 ms |
| Python loop (in-process) | 0.182 ms |
| C baseline (process) | 0.393 ms |

Release compilation took 156.517 ms for this one build. These figures are a single hosted-runner sample, not a stable performance guarantee. The native and C timings include process startup while the interpreter and Python timings do not, so the table is descriptive rather than a perfectly controlled speedup comparison. See [the successful CI run](https://github.com/themartgeluk/luma/actions/runs/48560966238).
