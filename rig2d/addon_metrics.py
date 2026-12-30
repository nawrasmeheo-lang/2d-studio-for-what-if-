"""Bounded timing and failure telemetry for trusted addon services."""
from collections import defaultdict, deque
from threading import RLock
from time import perf_counter

class Metrics:
    def __init__(self, capacity=128, clock=perf_counter):
        if capacity < 1: raise ValueError("capacity must be positive")
        self.capacity=capacity; self.clock=clock; self.lock=RLock()
        self.samples=defaultdict(lambda:deque(maxlen=capacity))
        self.failures=defaultdict(int)
    def call(self, registry, capability, *args, **kwargs):
        start=self.clock()
        try:
            return registry.call(capability,*args,**kwargs)
        except Exception:
            with self.lock: self.failures[capability]+=1
            raise
        finally:
            elapsed=max(0.,self.clock()-start)
            with self.lock: self.samples[capability].append(elapsed)
    def report(self):
        with self.lock:
            return {name:{"calls":len(values),"failures":self.failures[name],
                          "mean_ms":sum(values)/len(values)*1000,
                          "max_ms":max(values)*1000}
                    for name,values in self.samples.items() if values}
