# protocol.py
import cobs.cobs
import logging


class Protocol:
    def __init__(self, transport, delimiter=b'\0'):
        self.transport = transport
        self.delimiter = delimiter

    def send_command(self, cmd_msg) -> None:
        proto_frame = cmd_msg.SerializeToString()
        logging.debug(f"Serialized bytes: {proto_frame.hex()}")
        logging.debug(f"Serialized bytes: {len(proto_frame)}")
        # Leading + trailing delimiter. The leading one flushes any phantom
        # byte the board's UART latched at power-up / port-open as its own
        # throwaway packet, so the real frame that follows decodes cleanly
        # instead of being fused with the garbage into one undecodable packet.
        cobs_frame = self.delimiter + cobs.cobs.encode(proto_frame) + self.delimiter
        logging.debug(f"COBS bytes: {cobs_frame.hex()}")
        self.transport.send(cobs_frame)

    # Cap on how many undecodable frames we skip before giving up, so a line
    # that is *continuously* garbled (e.g. a wedged bridge) can't hang the CLI.
    MAX_RESYNC = 32

    def recv_response(self):
        """Return the next successfully-decoded frame payload.

        Undecodable frames — such as the leading garbage burst a warm (NRST)
        reset puts on the line while the board's TX pin floats — are skipped so
        we resync on the next delimiter and keep reading the board's real
        responses, instead of giving up on the first bad frame. Returns None
        only when the device actually goes quiet (a read times out with no
        complete frame), or after too many consecutive garbage frames."""
        for _ in range(self.MAX_RESYNC):
            cobs_frame = self.transport.recv_until(terminator=self.delimiter)
            logging.debug(f"Receive {len(cobs_frame)} bytes")
            if not cobs_frame.endswith(self.delimiter):
                return None  # timeout / incomplete frame -> device is quiet
            payload = cobs_frame[:-1]
            if not payload:
                continue     # bare/empty delimiter -> resync
            try:
                proto_bytes = cobs.cobs.decode(payload)
            except cobs.cobs.DecodeError:
                logging.warning(f"Skipping undecodable frame ({len(payload)} bytes), resyncing")
                continue
            logging.debug(f"Serialized bytes: {len(proto_bytes)}")
            return proto_bytes
        logging.error("Too many undecodable frames — giving up (link may be desynced)")
        return None
