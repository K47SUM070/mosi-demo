"""Qt bridge: one asyncio event loop per owned worker; no network on GUI thread."""
import asyncio
import threading
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from providers.conversation import RequestState


class AsyncWorker(QThread):
    notification = pyqtSignal(str, str, object)

    def __init__(self, controller, request, ticket, parent=None):
        super().__init__(parent)
        self.controller, self.request, self.ticket = controller, request, ticket
        self._loop = self._task = None
        self._cancelled = threading.Event()

    def run(self):
        async def run():
            self._loop = asyncio.get_running_loop()
            self._task = asyncio.current_task()
            if self._cancelled.is_set():
                return
            await self.controller.execute(self.request, self.ticket, self.notification.emit)
        try:
            asyncio.run(run())
        except asyncio.CancelledError:
            pass
        finally:
            self._loop = self._task = None

    def cancel(self):
        self._cancelled.set()
        loop, task = self._loop, self._task
        if loop and task:
            try:
                loop.call_soon_threadsafe(task.cancel)
            except RuntimeError:
                pass  # Loop already closed.


class ConversationBridge(QObject):
    notification = pyqtSignal(str, str, object)
    authorization_needed = pyqtSignal(str, object)

    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.current = None
        self.pending_id = None
        self.workers = set()
        self.state = RequestState.IDLE

    def submit(self, request):
        if self.current:
            raise ValueError("Solicitud en curso")
        self.current = request
        if request.operation:
            self.state = RequestState.AWAITING_AUTHORIZATION
            self.notification.emit("state", request.id, self.state)
            pending_id = self.controller.guardian.prepare_external(request.operation, self._authorized)
            self.pending_id = pending_id if self.state == RequestState.AWAITING_AUTHORIZATION else None
            # Exact-session grant may start the worker synchronously.
            if self.state == RequestState.AWAITING_AUTHORIZATION:
                self.authorization_needed.emit(self.pending_id, request.operation)
        else:
            self._start(None)

    def _authorized(self, ticket):
        request = self.current
        self.pending_id = None
        if request is None:
            return
        if ticket is None:
            self.controller.cancel(request.id)
            self.current = None
            self.state = RequestState.DENIED
            self.notification.emit("state", request.id, self.state)
            return
        self.state = RequestState.AUTHORIZED
        self.notification.emit("state", request.id, self.state)
        self._start(ticket)

    def _start(self, ticket):
        worker = AsyncWorker(self.controller, self.current, ticket, self)
        self.workers.add(worker)
        worker.notification.connect(self._on_event)
        # Bound QObject receiver: Qt disconnects queued retirement if its owner
        # is destroyed. A capturing lambda can outlive a closed Window.
        worker.finished.connect(self._retire)
        worker.start()

    def _retire(self):
        worker = self.sender()
        if worker is None:
            return
        self.workers.discard(worker)
        worker.deleteLater()

    def _on_event(self, kind, request_id, value):
        if self.current is None or request_id != self.current.id:
            return  # Discard queued late events after cancel/change/close.
        if kind == "state":
            self.state = value
            if value in (RequestState.COMPLETED, RequestState.ERROR):
                self.current = None
        self.notification.emit(kind, request_id, value)

    def cancel(self):
        if not self.current:
            return
        request_id = self.current.id
        self.controller.cancel(request_id)
        self.current = None
        pending, self.pending_id = self.pending_id, None
        if pending:
            self.controller.guardian.decide_external(pending, "cancel")
        for worker in self.workers:
            if worker.request.id == request_id:
                worker.cancel()
        self.state = RequestState.CANCELLED
        self.notification.emit("state", request_id, self.state)

    def shutdown(self):
        self.cancel()
        for worker in list(self.workers):
            worker.cancel()
        # Caller defers window destruction while these owned threads drain.
        return all(not worker.isRunning() for worker in self.workers)
