\# MaxiCP Native



Native CPython interface for MaxiCP using GraalVM Native Image.



\## Architecture



CPMpy

→ CPM\_maxicp\_native

→ Python ctypes wrapper

→ C ABI

→ maxicp\_native.dll

→ GraalVM Native Image

→ MaxiCP



The runtime path uses ordinary CPython. GraalPy and a separately started JVM are not required.



\## Requirements



\- Windows 11

\- Python 3.10+

\- Maven

\- Oracle GraalVM with Native Image

\- MaxiCP 0.0.4



\## Build



Run:



&#x20;   build\_native.bat



The resulting shared library is:



&#x20;   native\\maxicp\_native.dll



\## Python installation



Install the Python wrapper in editable mode:



&#x20;   python -m pip install -e .



\## Smoke test



&#x20;   python -c "from maxicp\_native import MaxiCP; cp=MaxiCP(); x=cp.int\_var(0,10); cp.eq(x,7); print(cp.solve(), x.value()); cp.close()"



Expected output:



&#x20;   True 7



\## CPMpy



When the CPMpy backend is installed and registered:



&#x20;   model.solve(solver="maxicp\_native")



The backend translates supported CPMpy expressions to MaxiCP operations while propagation, search, and optimization remain solver-side.



\## Notes



The native interface exposes a primitive C ABI using persistent solver and variable handles.



Solution values are snapshotted when solutions are discovered because search restores solver state during backtracking.



Optimization uses repeated bounded searches, which supports repeated and incremental optimization without leaving stale objective state in the persistent solver.



Time-limited search distinguishes:



\- completed search

\- timeout with an incumbent

\- timeout without an incumbent

\- unsatisfiability

