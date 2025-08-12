from fastapi import APIRouter
import subprocess

router = APIRouter()

@router.get("/healthz")
def healthz():
    return {"ok": True, "service": "abraham-ci", "version": "0.1.0"}

@router.post("/ci/trigger")
def ci_trigger():
    res = subprocess.run(["pytest", "-q"], capture_output=True, text=True)
    return {"returncode": res.returncode, "stdout": res.stdout, "stderr": res.stderr}

@router.get("/ci/metrics")
def ci_metrics():
    res = subprocess.run(["pytest", "-q"], capture_output=True, text=True)
    passed = res.returncode == 0
    return {"passed": passed, "summary": res.stdout.splitlines()[-1:] if res.stdout else []}
