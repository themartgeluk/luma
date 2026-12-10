"""Small, reproducible arithmetic-loop benchmark for interpreter/native/Python/C."""
from __future__ import annotations
import argparse, platform, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from luma.compiler import compile_file
from luma.interpreter import Interpreter
from luma.lexer import lex
from luma.parser import parse

def median_ms(fn,samples):
    values=[]
    for _ in range(samples):
        start=time.perf_counter();fn();values.append((time.perf_counter()-start)*1000)
    return statistics.median(values)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--iterations",type=int,default=50000)
    parser.add_argument("--samples",type=int,default=5)
    args=parser.parse_args()
    if args.iterations<1 or args.iterations>1_000_000:parser.error("--iterations must be between 1 and 1000000")
    if args.samples<1:parser.error("--samples must be positive")
    source=f"let total = 0\nrepeat {args.iterations} times\n    set total += 1\nend\nsay total\n"
    program=parse(lex(source),source,"<benchmark>")
    def interpreted():
        output=[];Interpreter(source=source,output=output.append).run(program)
        assert output==[str(args.iterations)]
    def python_loop():
        total=0
        for _ in range(args.iterations):total+=1
        assert total==args.iterations
    cc=shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:raise SystemExit("A C compiler is required for the native and C baselines.")
    with tempfile.TemporaryDirectory(prefix="luma-bench-") as temp:
        temp=Path(temp);luma= temp/"bench.luma";luma.write_text(source)
        native=temp/("bench.exe" if sys.platform=="win32" else "bench")
        compile_start=time.perf_counter();compile_file(luma,native,"release");compile_ms=(time.perf_counter()-compile_start)*1000
        cfile=temp/"baseline.c";cfile.write_text(f"#include <stdio.h>\nint main(void){{long long total=0;for(long long i=0;i<{args.iterations};++i)total+=1;printf(\"%lld\\n\",total);return 0;}}\n")
        cexe=temp/("baseline.exe" if sys.platform=="win32" else "baseline")
        cbuild=subprocess.run([cc,"-O2",str(cfile),"-o",str(cexe)],capture_output=True,text=True)
        if cbuild.returncode:raise SystemExit(cbuild.stderr)
        def native_run():
            result=subprocess.run([str(native)],capture_output=True,text=True,check=True)
            assert result.stdout.strip()==str(args.iterations)
        def c_run():
            result=subprocess.run([str(cexe)],capture_output=True,text=True,check=True)
            assert result.stdout.strip()==str(args.iterations)
        timings={
            "LUMA interpreter":median_ms(interpreted,args.samples),
            "LUMA native (process)":median_ms(native_run,args.samples),
            "Python loop":median_ms(python_loop,args.samples),
            "C baseline (process)":median_ms(c_run,args.samples),
        }
        print(f"Host: {platform.platform()} | iterations: {args.iterations} | median of {args.samples}")
        print(f"LUMA native release compile time: {compile_ms:.3f} ms (one build, not included below)")
        for name,value in timings.items():print(f"{name:24s} {value:10.3f} ms")
        print("Note: native/C timings include process startup; interpreter/Python timings are in-process.")
if __name__=="__main__":main()
