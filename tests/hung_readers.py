"""Leituras presas de propósito, para rodar dentro do processo leitor.

Cada uma se conecta ao teste, avisa que começou e nunca termina. A conexão só se
fecha quando o processo morre: é a prova de que ele foi encerrado.
"""

import logging
import os
import socket
import threading
import time

ADDRESS_VARIABLE = "EXTRATOR_TESTE_LEITOR"


def _hang():
    host, port = os.environ[ADDRESS_VARIABLE].split(":")
    connection = socket.create_connection((host, int(port)))
    connection.sendall(b"lendo\n")
    threading.Event().wait()


def read_note(_tarefa):
    _hang()


def read_image(_image_bytes):
    _hang()


def speak(text):
    logging.getLogger("leitor.teste").warning(text)
    return os.getpid()


def fail(text):
    raise ValueError(text)


def die(code):
    os._exit(code)


class Probe:
    """Lado do teste: espera as leituras começarem e confirma que morreram."""

    def __init__(self):
        self.server = socket.create_server(("127.0.0.1", 0))
        self.server.settimeout(60)
        self.address = f"127.0.0.1:{self.server.getsockname()[1]}"
        self.connections = []

    def wait_reading(self):
        connection, _ = self.server.accept()
        connection.settimeout(60)
        assert connection.recv(16).startswith(b"lendo")
        self.connections.append(connection)

    def assert_gone(self, timeout=3.0):
        deadline = time.monotonic() + timeout
        for connection in self.connections:
            connection.settimeout(max(0.01, deadline - time.monotonic()))
            try:
                assert connection.recv(16) == b"", "o processo leitor continua vivo"
            except ConnectionResetError:
                pass  # No Windows, o fim do processo chega como reset.

    def close(self):
        for connection in self.connections:
            connection.close()
        self.server.close()
