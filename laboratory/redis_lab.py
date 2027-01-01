import logging
import socket
import socketserver
import threading


class RedisHandler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(2)

        try:
            data = self.request.recv(1024)

            if b"PING" in data.upper():
                self.request.sendall(b"+PONG\r\n")
            else:
                self.request.sendall(b"-ERR unsupported command\r\n")

        except OSError as error:
            logging.getLogger(__name__).debug("Local lab socket closed or timed out: %s", type(error).__name__)


class RedisLab:
    def __init__(self, scenario):
        if scenario not in {
            "service_stopped",
            "wrong_port"
        }:
            raise ValueError("Unsupported scenario")

        self.scenario = scenario

        self.server = socketserver.TCPServer(
            ("127.0.0.1", 0),
            RedisHandler,
            bind_and_activate=False
        )

        self.server.server_bind()

        self.service_port = self.server.server_address[1]
        self.application_port = self.service_port

        self.thread = None
        self.wrong_port_socket = None

        if scenario == "wrong_port":
            self.wrong_port_socket = socket.socket()

            self.wrong_port_socket.bind(
                ("127.0.0.1", 0)
            )

            self.application_port = (
                self.wrong_port_socket.getsockname()[1]
            )

            self.start_service()

    def start_service(self):
        if self.thread is not None:
            return

        self.server.server_activate()

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True
        )

        self.thread.start()

    def ping(self, port):
        try:
            with socket.create_connection(
                ("127.0.0.1", port),
                timeout=1
            ) as connection:

                connection.settimeout(1)

                connection.sendall(b"PING\r\n")

                response = connection.recv(1024)

                return response.strip() == b"+PONG"

        except OSError:
            return False

    def probe(self):
        service_running = self.ping(
            self.service_port
        )

        application_connected = self.ping(
            self.application_port
        )

        return {
            "service": "redis",
            "service_running": service_running,
            "port_matches": (
                self.application_port == self.service_port
            ),
            "application_connected": application_connected,
            "service_port": self.service_port,
            "application_port": self.application_port
        }

    def describe_incident(self):
        evidence = self.probe()

        return (
            "A local application reports Redis connection refused. "
            f"Service responds to PING: "
            f"{evidence['service_running']}. "
            f"Application port matches service port: "
            f"{evidence['port_matches']}. "
            f"Application connectivity: "
            f"{evidence['application_connected']}."
        )

    def apply_runbook(self, reference):
        evidence = self.probe()

        if evidence["application_connected"]:
            raise RuntimeError(
                "Application is already healthy"
            )

        if reference == "REDIS-STOPPED-01":
            if (
                evidence["service_running"]
                or not evidence["port_matches"]
            ):
                raise RuntimeError(
                    "Runbook contradicts diagnostic evidence"
                )

            self.start_service()

        elif reference == "REDIS-PORT-01":
            if (
                not evidence["service_running"]
                or evidence["port_matches"]
            ):
                raise RuntimeError(
                    "Runbook contradicts diagnostic evidence"
                )

            self.application_port = self.service_port

        else:
            raise ValueError("Runbook is not allowlisted")

        return self.probe()

    def close(self):
        if self.thread is not None:
            self.server.shutdown()
            self.thread.join(timeout=2)

        self.server.server_close()

        if self.wrong_port_socket is not None:
            self.wrong_port_socket.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()