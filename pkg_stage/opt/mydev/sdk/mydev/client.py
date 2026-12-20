import json
import socket
from pathlib import Path

SOCK_PATH = Path("/tmp/dorisd.sock")

def send_cmd(cmd: str, **kwargs) -> dict:
    payload = {"cmd": cmd, **kwargs}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.connect(str(SOCK_PATH))
        sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        data = sock.recv(65536).decode("utf-8").strip()
        return json.loads(data)

if __name__ == "__main__":
    print("Audit:", send_cmd("sysra1n.audit"))
    print("Emit:", send_cmd("mod.emit", event="on_command", payload={"action": "status"}))

