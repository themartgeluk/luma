# Benchmarks

No performance numbers are published in this phase because a controlled interpreter-versus-native benchmark suite has not been run. Comparing unlike workloads or reporting unmeasured estimates would be misleading.

The C backend removes Python interpreter dispatch for supported scalar programs, but end-to-end performance depends on workload, compiler, startup costs and platform. Future benchmark work should use identical algorithms and outputs, warmups, multiple samples, and separate process startup from steady-state execution. Include Python and a compiled C baseline.
