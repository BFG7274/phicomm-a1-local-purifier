"""Constants for the Phicomm A1 air purifier integration."""

DOMAIN = "phicomm_a1_local_purifier"

CONF_PORT = "port"
DEFAULT_PORT = 9000

PLATFORMS = ["fan"]

MANUFACTURER = "Phicomm"
MODEL = "A1 Air Purifier"

MODE_OFF = 0
MODE_ON = 1
MODE_NORMAL = 2
MODE_SILENT = 4
MODE_TURBO = 5

MIN_SPEED = 30
MAX_SPEED = 85

PRESET_MODE_NORMAL = "normal"
PRESET_MODE_SILENT = "silent"
PRESET_MODE_TURBO = "turbo"
PRESET_MODES = [PRESET_MODE_NORMAL, PRESET_MODE_SILENT, PRESET_MODE_TURBO]

SIGNAL_A1_UPDATE = f"{DOMAIN}_update"
SIGNAL_A1_CONNECTED = f"{DOMAIN}_connected"
SIGNAL_A1_DISCONNECTED = f"{DOMAIN}_disconnected"

MSG_TYPE_MODE = "mode"
MSG_TYPE_CONTROL = "control"

DEFAULT_HEADER = (
    b"\xaa\x7f\x1e\x15~b9\x8f\x0b\x00\x00\x00\x00\x00\x00\x00\x00"
    b"\xb0\xf8\x93&\xe7Q\x00=A1\x04"
)
DEFAULT_FOOTER = b"\xff#END#"
