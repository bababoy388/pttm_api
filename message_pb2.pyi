import nanopb_pb2 as _nanopb_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class AD5290_Message(_message.Message):
    __slots__ = ("manual_mode", "auto_mode", "settings_mode")
    class Manual_Mode(_message.Message):
        __slots__ = ("resistance",)
        RESISTANCE_FIELD_NUMBER: _ClassVar[int]
        resistance: int
        def __init__(self, resistance: _Optional[int] = ...) -> None: ...
    class Auto_Mode(_message.Message):
        __slots__ = ("file_name",)
        FILE_NAME_FIELD_NUMBER: _ClassVar[int]
        file_name: str
        def __init__(self, file_name: _Optional[str] = ...) -> None: ...
    class Settings_Mode(_message.Message):
        __slots__ = ("row_delay_ms", "target_column_name", "column_amount", "start_row", "end_row", "batch_size", "file_delay", "scale_batch")
        ROW_DELAY_MS_FIELD_NUMBER: _ClassVar[int]
        TARGET_COLUMN_NAME_FIELD_NUMBER: _ClassVar[int]
        COLUMN_AMOUNT_FIELD_NUMBER: _ClassVar[int]
        START_ROW_FIELD_NUMBER: _ClassVar[int]
        END_ROW_FIELD_NUMBER: _ClassVar[int]
        BATCH_SIZE_FIELD_NUMBER: _ClassVar[int]
        FILE_DELAY_FIELD_NUMBER: _ClassVar[int]
        SCALE_BATCH_FIELD_NUMBER: _ClassVar[int]
        row_delay_ms: int
        target_column_name: str
        column_amount: int
        start_row: int
        end_row: int
        batch_size: int
        file_delay: int
        scale_batch: int
        def __init__(self, row_delay_ms: _Optional[int] = ..., target_column_name: _Optional[str] = ..., column_amount: _Optional[int] = ..., start_row: _Optional[int] = ..., end_row: _Optional[int] = ..., batch_size: _Optional[int] = ..., file_delay: _Optional[int] = ..., scale_batch: _Optional[int] = ...) -> None: ...
    MANUAL_MODE_FIELD_NUMBER: _ClassVar[int]
    AUTO_MODE_FIELD_NUMBER: _ClassVar[int]
    SETTINGS_MODE_FIELD_NUMBER: _ClassVar[int]
    manual_mode: AD5290_Message.Manual_Mode
    auto_mode: AD5290_Message.Auto_Mode
    settings_mode: AD5290_Message.Settings_Mode
    def __init__(self, manual_mode: _Optional[_Union[AD5290_Message.Manual_Mode, _Mapping]] = ..., auto_mode: _Optional[_Union[AD5290_Message.Auto_Mode, _Mapping]] = ..., settings_mode: _Optional[_Union[AD5290_Message.Settings_Mode, _Mapping]] = ...) -> None: ...

class AD5290_Response(_message.Message):
    __slots__ = ("log", "ack")
    class Log_Message(_message.Message):
        __slots__ = ("text",)
        TEXT_FIELD_NUMBER: _ClassVar[int]
        text: str
        def __init__(self, text: _Optional[str] = ...) -> None: ...
    class Ack_Message(_message.Message):
        __slots__ = ("success", "echoed_msg")
        SUCCESS_FIELD_NUMBER: _ClassVar[int]
        ECHOED_MSG_FIELD_NUMBER: _ClassVar[int]
        success: bool
        echoed_msg: AD5290_Message
        def __init__(self, success: _Optional[bool] = ..., echoed_msg: _Optional[_Union[AD5290_Message, _Mapping]] = ...) -> None: ...
    LOG_FIELD_NUMBER: _ClassVar[int]
    ACK_FIELD_NUMBER: _ClassVar[int]
    log: AD5290_Response.Log_Message
    ack: AD5290_Response.Ack_Message
    def __init__(self, log: _Optional[_Union[AD5290_Response.Log_Message, _Mapping]] = ..., ack: _Optional[_Union[AD5290_Response.Ack_Message, _Mapping]] = ...) -> None: ...
