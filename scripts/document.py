"""Read a private staging copy through a collaborative, document-only server."""
import ctypes
import os
import signal
import sys

if sys.platform != "linux":
    raise SystemExit("Linux required")
parent = os.getppid()
if ctypes.CDLL(None).prctl(1, signal.SIGKILL, 0, 0, 0) or parent != os.getppid():
    raise SystemExit(1)

from jupyter_server.serverapp import ServerApp
from jupyter_server.services.kernels.kernelmanager import AsyncMappingKernelManager
from tornado.web import HTTPError


class NoKernels(AsyncMappingKernelManager):
    async def start_kernel(self, **kwargs):
        raise HTTPError(403)


app = ServerApp.instance(kernel_manager_class=NoKernels)
app.initialize(["--no-browser", "--ServerApp.ip=127.0.0.1", "--ServerApp.port="+sys.argv[1],
                "--ServerApp.port_retries=0", "--ServerApp.terminals_enabled=False",
                "--ServerApp.open_browser=False", "--ServerApp.log_level=ERROR"])
if not isinstance(app.kernel_manager, NoKernels):
    raise SystemExit("kernel manager")
if "jupyter_server_ydoc" not in app.extension_manager.extensions:
    raise SystemExit("collaboration disabled")
app.start()
