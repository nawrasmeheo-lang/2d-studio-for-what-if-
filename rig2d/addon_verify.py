"""Small repeatable Python/native parity and timing probe."""
from time import perf_counter
from .native_backend import NativeBackend, python_deform_points

def verify_native(count=10000, rounds=10, tolerance=1e-9):
    if count<1 or rounds<1 or tolerance<0: raise ValueError("invalid benchmark settings")
    points=[(i*.125,-i*.25) for i in range(count)]
    matrix=(.8,.2,-.2,.8,12.,-7.)
    backend=NativeBackend().load()
    expected=python_deform_points(points,matrix)
    actual=backend.deform_points(points,matrix)
    error=max(max(abs(a-b) for a,b in zip(p,q)) for p,q in zip(actual,expected))
    if error>tolerance: raise AssertionError(f"native parity error: {error}")
    def measure(fn):
        start=perf_counter()
        for _ in range(rounds): fn(points,matrix)
        return (perf_counter()-start)/rounds
    python_time=measure(python_deform_points)
    native_time=measure(backend.deform_points)
    return {"points":count,"max_error":error,"python_seconds":python_time,
            "native_seconds":native_time,"speedup":python_time/native_time if native_time else None}

if __name__=="__main__":
    import json
    print(json.dumps(verify_native(),indent=2))
