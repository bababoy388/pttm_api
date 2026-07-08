# transport.py
import serial
from dataclasses import dataclass
import logging


@dataclass
class UartConfig:
    port: str
    baudrate: int = 115200
    timeout: float | None = 7


class UartTransport:
    def __init__(self, cfg: UartConfig):
        self._cfg = cfg
        self._ser = None

    def open(self):
        if self._ser is None:
            self._ser = serial.Serial(
                port=self._cfg.port,
                baudrate=self._cfg.baudrate,
                timeout=self._cfg.timeout,
            )
            # Drop any bytes left in the OS buffers from a previous session
            # (e.g. trailing logs the last command didn't drain, or garbage
            # from the port-open transient), so the next read starts on a
            # clean frame boundary instead of mid-frame.
            self._ser.reset_input_buffer()
            self._ser.reset_output_buffer()

    def close(self):
        if self._ser is not None:
            self._ser.close()
            self._ser = None

    def send(self, data: bytes):
        n = self._ser.write(data)
        logging.info(f"Sent {n} bytes")

    def recv(self, n: int) -> bytes:
        return self._ser.read(n)

    def recv_until(self, terminator: bytes, max_len: int = 4096) -> bytes:
        buf = self._ser.read_until(expected=terminator)
        return buf
