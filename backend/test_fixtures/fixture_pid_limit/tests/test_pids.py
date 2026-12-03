# Harmless process creation fixture for Docker 64 PID limit testing ONLY
import multiprocessing, time

def _worker():
    time.sleep(2)

def test_pid_limit():
    procs = [multiprocessing.Process(target=_worker) for _ in range(80)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
