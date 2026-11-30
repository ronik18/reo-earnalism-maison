"""A live server whose teardown waits for the requests the browser left behind.

A browser test ends as soon as its last assertion passes, but the page it drove may still be talking to the live
server: the reader hydrates, saves progress, asks for grants, checks rate limits. Closing the browser context drops
the sockets, yet the request threads that already started keep running their transactions. The
TransactionTestCase flush then TRUNCATEs every table while those transactions lock rows in a different order, and
PostgreSQL resolves the cycle by killing the flush (deadlock detected); the rows leak into the next test, and a
keep-alive thread's persistent connection can outlive the run ("database is being accessed by other users").

This server counts its request threads. A request thread ends only after its socket is closed and Django's
close_request has closed its database connections, so "no request threads" means no live-server transaction and
no live-server connection. The test case waits for that state after its cleanups (which close the browser
contexts) and before the flush.
"""
import threading
import time

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test.testcases import LiveServerThread
from django.core.servers.basehttp import ThreadedWSGIServer

DRAIN_SECONDS = 30


class DrainingWSGIServer(ThreadedWSGIServer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.idle = threading.Condition()
        self.busy = 0

    def process_request_thread(self, request, client_address):
        with self.idle:
            self.busy += 1
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self.idle:
                self.busy -= 1
                self.idle.notify_all()

    def wait_idle(self, timeout):
        deadline = time.monotonic() + timeout
        with self.idle:
            while self.busy:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return self.busy
                self.idle.wait(remaining)
        return 0


class DrainingLiveServerThread(LiveServerThread):
    server_class = DrainingWSGIServer


class DrainingLiveServerTestCase(StaticLiveServerTestCase):
    """StaticLiveServerTestCase that flushes only after every live-server request thread has finished."""
    server_thread_class = DrainingLiveServerThread

    def _fixture_teardown(self):
        # Runs after doCleanups (browser contexts are closed) and before the TRUNCATE flush.
        busy = self.server_thread.httpd.wait_idle(DRAIN_SECONDS)
        if busy:
            raise AssertionError(f'{busy} live-server request thread(s) still running {DRAIN_SECONDS} s after the browser '
                                 'closed; flushing now would race their transactions')
        super()._fixture_teardown()
