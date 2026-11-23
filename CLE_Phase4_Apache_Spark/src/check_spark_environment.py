"""Check Java and PySpark availability before starting the lab."""
import os
import shutil
import subprocess
import sys

def run(command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=15)
        return (result.stdout or result.stderr).strip()
    except Exception as exc:
        return f"Could not run command: {exc}"

print("Python:", sys.version.split()[0])
print("JAVA_HOME:", os.environ.get("JAVA_HOME", "(not set)"))
print("java executable:", shutil.which("java") or "NOT FOUND")
if shutil.which("java"):
    print("Java version:")
    print(run(["java", "-version"]))
try:
    import pyspark
    print("PySpark version:", pyspark.__version__)
except ImportError:
    print("PySpark: NOT INSTALLED")
print("\nIf Java or PySpark is missing, follow README.md setup instructions.")
