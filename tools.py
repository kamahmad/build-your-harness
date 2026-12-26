import subprocess
from pathlib import Path

TOOLS = {}


# Turn a function into a tool the model can call
def tool(description, **params):
    def register(fn):
        TOOLS[fn.__name__] = {
            "run": fn,
            "schema": {
                "name": fn.__name__,
                "description": description,
                "input_schema": {
                    "type": "object",
                    "properties": {name: {"type": "string", "description": text} for name, text in params.items()},
                    "required": list(params),
                },
            },
        }
        return fn
    return register


@tool("List every file under a folder.", path="Folder, e.g. .")
def list_files(path):
    files = Path(path).rglob("*")
    skip = lambda f: any(p.startswith(".") or p == "__pycache__" for p in f.relative_to(path).parts)  # .venv, .git, caches
    return "\n".join(sorted(str(f) for f in files if f.is_file() and not skip(f)))


@tool("Read a file.", path="File path")
def read_file(path):
    return Path(path).read_text()


@tool("Create or overwrite a file.", path="File path", content="Full file content")
def write_file(path, content):
    Path(path).write_text(content)
    return f"Wrote {path}"


@tool("Run a shell command, e.g. python -m pytest -q.", command="The command")
def bash(command):
    done = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
    return f"exit {done.returncode}\n{done.stdout}{done.stderr}"
