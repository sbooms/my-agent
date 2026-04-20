import os
import base64
import mimetypes
import subprocess
import tempfile
from pathlib import Path

from mcp.server.fastmcp import FastMCP

TIMEOUT_SECONDS = 60
MAX_FILE_SIZE = 10 * 1024 * 1024

mcp = FastMCP("mcp-server-code", host="0.0.0.0", port=5003)


@mcp.tool()
def run_python_script(code: str) -> dict:
    """Execute a Python script and return the output. Generated files (charts, images, etc.) are returned as base64-encoded content. Libraries available: matplotlib, pandas, numpy, seaborn, openpyxl."""
    with tempfile.TemporaryDirectory() as tmpdir:
        script_path = os.path.join(tmpdir, "script.py")
        with open(script_path, "w") as f:
            f.write(code)

        try:
            result = subprocess.run(
                ["python", script_path],
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                cwd=tmpdir,
                env={**os.environ, "MPLBACKEND": "Agg"},
            )
            stdout = result.stdout
            stderr = result.stderr
        except subprocess.TimeoutExpired:
            return {"stdout": "", "stderr": f"Execution timed out after {TIMEOUT_SECONDS} seconds", "files": []}
        except Exception as e:
            return {"stdout": "", "stderr": f"Execution error: {str(e)}", "files": []}

        files = []
        for fpath in Path(tmpdir).iterdir():
            if fpath.name == "script.py" or not fpath.is_file():
                continue
            if fpath.stat().st_size > MAX_FILE_SIZE:
                continue
            mime_type, _ = mimetypes.guess_type(str(fpath))
            if mime_type is None:
                mime_type = "application/octet-stream"
            content_b64 = base64.b64encode(fpath.read_bytes()).decode("utf-8")
            files.append({"name": fpath.name, "content_base64": content_b64, "mime_type": mime_type})

        return {"stdout": stdout, "stderr": stderr, "files": files}


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    from starlette.responses import JSONResponse
    return JSONResponse({"status": "ok", "server": "mcp-server-code"})


if __name__ == "__main__":
    mcp.run(transport="sse")
