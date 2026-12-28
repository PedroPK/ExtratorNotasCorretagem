"""Leitura de arquivos em processos que podem ser encerrados no meio.

Cada leitura roda num processo leitor, reaproveitado nas leituras seguintes. Quem
pede a leitura confere o pedido de parada a cada 0,1 s; com a parada pedida, o
processo é encerrado e um novo é criado na próxima leitura.

Só função de módulo e argumentos simples atravessam os processos. Nada de senha
passa por aqui: o leitor lê a configuração por conta própria.
"""

from __future__ import annotations

import itertools
import logging
import multiprocessing
import os
import signal
import threading
from typing import Any, Callable

logger = logging.getLogger(__name__)

NAME_PREFIX = "leitor-"
STUCK_MESSAGE = "Não foi possível encerrar a leitura."
DIED_MESSAGE = "O processo de leitura terminou de forma inesperada."
_POLL_SECONDS = 0.1
_KILL_WAIT_SECONDS = 2.0

# Os testes que simulam a leitura dentro do próprio processo desligam o leitor.
enabled = True


class ReadingInterruptedError(Exception):
    """A parada foi pedida e a leitura foi encerrada."""


class ReadingError(RuntimeError):
    """A leitura falhou dentro do processo leitor."""


def is_reader_process() -> bool:
    return multiprocessing.current_process().name.startswith(NAME_PREFIX)


class _ForwardLogs(logging.Handler):
    """Manda as mensagens do leitor para o log da aplicação."""

    def __init__(self, send: Callable[[tuple], None]) -> None:
        super().__init__()
        self._send = send

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._send(("log", record.name, record.levelno, record.getMessage()))
        except OSError:
            self.handleError(record)


def _exit_with_parent() -> None:
    """Uma aplicação morta à força não deixa leitor ocupado para trás."""
    parent = multiprocessing.parent_process()
    if parent is not None:
        parent.join()
        os._exit(0)


def _serve(connection: Any, log_level: int) -> None:
    """Laço do processo leitor."""
    # O Ctrl+C do terminal é tratado pela aplicação, que encerra os leitores.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    threading.Thread(target=_exit_with_parent, daemon=True).start()
    lock = threading.Lock()

    def send(message: tuple) -> None:
        with lock:
            connection.send(message)

    root = logging.getLogger()
    root.handlers = [_ForwardLogs(send)]
    root.setLevel(log_level)
    send(("ready",))
    while True:
        try:
            function, args = connection.recv()
        except (EOFError, OSError):
            return
        try:
            answer = ("ok", function(*args))
        except Exception as exc:
            answer = ("error", str(exc))
        send(answer)


class _Reader:
    _numbers = itertools.count(1)

    def __init__(self, key: str) -> None:
        context = multiprocessing.get_context("spawn")
        self.key = key
        self.ready = False
        self.connection, child = context.Pipe()
        self.process = context.Process(
            target=_serve,
            args=(child, logging.getLogger().getEffectiveLevel()),
            name=f"{NAME_PREFIX}{next(self._numbers)}",
            daemon=True,
        )
        try:
            self.process.start()
        finally:
            child.close()

    def receive(self, should_stop: Callable[[], bool]) -> tuple:
        """Próxima resposta do leitor, repassando as mensagens de log."""
        while True:
            if should_stop():
                raise ReadingInterruptedError
            if not self.connection.poll(_POLL_SECONDS):
                continue
            message = self.connection.recv()
            if message[0] != "log":
                return message
            logging.getLogger(message[1]).log(message[2], message[3])

    def kill(self) -> bool:
        """Encerra o processo; falso quando ele continua vivo."""
        try:
            self.process.kill()
            self.process.join(_KILL_WAIT_SECONDS)
        except OSError as exc:
            logger.error("Erro ao encerrar o leitor %s: %s", self.process.pid, exc)
        self.connection.close()
        return not self.process.is_alive()


class ReaderPool:
    """Leitores ociosos e ocupados desta aplicação."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._idle: dict[str, list[_Reader]] = {}
        self._busy: set[_Reader] = set()
        self._stuck: list[_Reader] = []

    def run(self, function: Callable, args: tuple, should_stop: Callable[[], bool]) -> Any:
        """Executa function(*args) num leitor, encerrando-o se a parada for pedida."""
        if should_stop():
            raise ReadingInterruptedError
        reader = self._acquire(function.__name__)
        try:
            if not reader.ready:
                reader.receive(should_stop)
                reader.ready = True
            reader.connection.send((function, args))
            status, value = reader.receive(should_stop)
        except (EOFError, OSError) as exc:
            self._discard(reader)
            raise ReadingError(DIED_MESSAGE) from exc
        except BaseException:
            self._discard(reader)
            raise
        with self._lock:
            # Depois de close_all, o leitor já não é desta lista.
            if reader in self._busy:
                self._busy.remove(reader)
                self._idle.setdefault(reader.key, []).append(reader)
        if status == "error":
            raise ReadingError(value)
        return value

    def _acquire(self, key: str) -> _Reader:
        with self._lock:
            idle = self._idle.get(key, [])
            while idle:
                reader = idle.pop()
                if reader.process.is_alive():
                    self._busy.add(reader)
                    return reader
                reader.connection.close()
        reader = _Reader(key)
        with self._lock:
            self._busy.add(reader)
        return reader

    def _discard(self, reader: _Reader) -> None:
        dead = reader.kill()
        with self._lock:
            self._busy.discard(reader)
            if not dead:
                logger.error("%s Processo %s.", STUCK_MESSAGE, reader.process.pid)
                self._stuck.append(reader)

    def stuck(self) -> bool:
        """Verdadeiro enquanto há leitura que não foi possível encerrar."""
        with self._lock:
            self._stuck = [reader for reader in self._stuck if reader.process.is_alive()]
            return bool(self._stuck)

    def processes(self) -> list:
        with self._lock:
            idle = [reader for readers in self._idle.values() for reader in readers]
            return [reader.process for reader in [*idle, *self._busy, *self._stuck]]

    def close_all(self) -> None:
        with self._lock:
            idle = [reader for readers in self._idle.values() for reader in readers]
            self._idle = {}
        for reader in idle:
            reader.kill()
        with self._lock:
            busy = list(self._busy)
        for reader in busy:
            # A thread dona do leitor vê o fim da conexão e o descarta.
            reader.process.kill()


readers = ReaderPool()
