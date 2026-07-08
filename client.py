# pttm/client.py
import message_pb2
from transport import UartConfig, UartTransport
from protocol import Protocol


class PTTMClient:
    def __init__(self, port, baudrate=115200, timeout=3.0):
        self._cfg = UartConfig(port=port, baudrate=baudrate, timeout=timeout)
        # `| None` tells the type checker these start unset and are created in __enter__
        self._transport: UartTransport | None = None
        self._protocol:  Protocol | None      = None

    # ---- lifecycle (topic 11) ----
    def __enter__(self):
        self._transport = UartTransport(self._cfg)
        self._transport.open()
        self._protocol = Protocol(self._transport)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._transport is not None:
            self._transport.close()

    @property
    def _proto(self) -> Protocol:
        """Return the live protocol, or raise if used outside a `with` block.
        Narrows Protocol | None -> Protocol so callers (and the type checker)
        can rely on it being present."""
        if self._protocol is None:
            raise RuntimeError(
                "PTTMClient is not connected — use it as: "
                "`with PTTMClient(port) as board: ...`"
            )
        return self._protocol

    # ---- high-level API methods ----
    def manual(self, resistance: int):
        # AD5270/5271 is a 10-bit pot: 1024 wiper positions, codes 0..1023
        if not (0 <= resistance <= 65536):                # topic 8 — validate
            raise ValueError(f"resistance must be 0-65536, got {resistance}")
        msg = message_pb2.AD5290_Message()
        msg.manual_mode.resistance = resistance          # topic 18 — select oneof arm
        self._proto.send_command(msg)                 # topic 19

    def stop(self):
        self.manual(0)                                   # stop = manual 0

    def auto(self, filename: str = "data.csv"):
        msg = message_pb2.AD5290_Message()
        msg.auto_mode.file_name = filename
        self._proto.send_command(msg)

    def settings(self, **kwargs):
        """Update only the settings fields provided as keyword arguments."""
        msg = message_pb2.AD5290_Message()
        s = msg.settings_mode
        for key, value in kwargs.items():                # topic 5 — iterate kwargs
            setattr(s, key, value)                       # set field by name
        self._proto.send_command(msg)

    def read_response(self):
        """Read one response frame. Returns a parsed AD5290_Response,
        or None on timeout (no frame) / undecodable frame."""
        raw = self._proto.recv_response()             # topic 19
        if not raw:                                       # None (bad COBS) or b'' (timeout)
            return None
        resp = message_pb2.AD5290_Response()
        resp.ParseFromString(raw)                        # topic 18
        return resp

    def read_responses(self):
        """Yield responses until the device goes quiet (a read times out).
        Iterate with:  for resp in board.read_responses(): ..."""
        while True:
            resp = self.read_response()
            if resp is None:
                return                                   # topic 19 — idle, stop
            yield resp
