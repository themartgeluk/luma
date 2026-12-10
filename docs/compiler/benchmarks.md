# Benchmarks

Run `python benchmarks/compiler/run.py --iterations 50000 --samples 5` from the repository root. The harness compares one equivalent arithmetic-loop workload across the LUMA interpreter, release-native LUMA executable, Python loop and a compiled C baseline. It verifies the result before recording each sample and reports median wall-clock time. Native compilation time is reported separately. Native/C process measurements include process startup; interpreter/Python measurements run in-process, so interpret the comparison accordingly.

The benchmark does not claim coverage of functions, string manipulation or collections: those constructs are not currently supported by the native backend. Do not extrapolate this microbenchmark into general performance claims. No performance numbers are committed as universal results because CI hardware and load vary.
