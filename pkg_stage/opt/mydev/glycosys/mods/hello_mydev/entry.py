import json
import os

event = os.environ.get("MYDEV_EVENT", "unknown")
payload = json.loads(os.environ.get("MYDEV_PAYLOAD", "{}"))

print(json.dumps({
    "mod": os.environ.get("MYDEV_MOD_ID"),
    "handled_event": event,
    "status": "ok",
    "echo": payload
}))
