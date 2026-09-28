\# MaxiCP Native



Native CPython interface for MaxiCP using GraalVM Native Image.



\## Architecture



```

CPMpy

&#x20; ↓

CPM\_maxicp\_native

&#x20; ↓

Python ctypes wrapper

&#x20; ↓

C ABI

&#x20; ↓

maxicp\_native.dll

&#x20; ↓

GraalVM Native Image

&#x20; ↓

MaxiCP

```



The runtime path uses ordinary CPython. GraalPy and a separately started JVM are not required.



\## Requirements



The project was developed and tested with:



\- Windows 11 (64-bit)

\- Python 3.13

\- Oracle GraalVM JDK 25

\- GraalVM Native Image

\- Apache Maven

\- MaxiCP 0.0.4



Java, Maven, and `native-image.cmd` must be available on PATH.



Verify the installation with:



```bat

java -version

mvn -version

native-image.cmd --version

python --version

```



\## Build



Clone this repository and enter its directory:



```bat

git clone <THIS-REPOSITORY-URL>

cd maxicp-native

```



Build the Native Image shared library:



```bat

build\_native.bat

```



Maven automatically resolves the MaxiCP 0.0.4 dependency.



The build script compiles the Java integration, constructs the dependency classpath, and invokes GraalVM Native Image with `-O3`.



The resulting shared library is:



```

native\\maxicp\_native.dll

```



\## Python installation



A virtual environment is recommended:



```bat

python -m venv .venv

.venv\\Scripts\\activate

```



Install the Python wrapper in editable mode:



```bat

python -m pip install -e .

```



The wrapper locates `native\\maxicp\_native.dll` relative to its own source file, so no absolute DLL path or `PYTHONPATH` configuration is required.



\## Smoke test



Run:



```bat

python -c "from maxicp\_native import MaxiCP; cp=MaxiCP(); x=cp.int\_var(0,10); cp.eq(x,7); print(cp.solve(), x.value()); cp.close()"

```



Expected output:



```

True 7

```



\## CPMpy



When the corresponding CPMpy backend is installed and registered, MaxiCP can be selected through CPMpy with:



```python

model.solve(solver="maxicp\_native")

```



The CPMpy backend translates supported CPMpy expressions to MaxiCP operations while propagation, search, and optimization remain solver-side.



\## Notes



The native interface exposes a primitive C ABI using persistent solver and variable handles.



Solution values are snapshotted when solutions are discovered because search restores solver state during backtracking.



Optimization uses repeated bounded searches, which supports repeated and incremental optimization without leaving stale objective state in the persistent solver.



Time-limited search distinguishes:



\- completed search

\- timeout with an incumbent

\- timeout without an incumbent

\- unsatisfiability

