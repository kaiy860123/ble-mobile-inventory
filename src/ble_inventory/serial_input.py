"""USB XIAO receiver: bounded request/response clock mapping and raw capture."""
import asyncio
import json
import math
import threading
import time
import hashlib
import secrets
import re
import os
from pathlib import Path
from .inputs import decode_advertisement


def decode_frame(frame, request, sent_utc, elapsed):
    """No device UTC assumption. Events retain ages in the raw log.

    Engine batch uses response midpoint; event ages are limited to one second.
    RTT is an uncertainty bound, not a promise of accurate radio timestamps.
    """
    if not 0 <= elapsed <= 0.25:
        raise ValueError("USB response timeout / excessive RTT")
    if not isinstance(frame, dict):
        raise ValueError("USB frame must be a JSON object")
    if frame.get("protocol") != "xiao-scan-v1" or type(frame.get("request")) is not int or frame.get("request") != request:
        raise ValueError("USB protocol or request mismatch")
    for key in ("boot", "uptime_us", "dropped"):
        if type(frame.get(key)) is not int or frame[key] < 0:
            raise ValueError("Invalid receiver counters")
    capabilities = frame.get('capabilities', [])
    if not isinstance(capabilities, list) or len(capabilities) > 16 or any(
            not isinstance(value, str) or len(value) > 64 for value in capabilities):
        raise ValueError("Invalid receiver capabilities")
    events = frame.get("events")
    if not isinstance(events, list) or len(events) > 128:
        raise ValueError("Invalid receiver events")
    latest = {}
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("USB event must be a JSON object")
        age = event.get("age_us")
        rssi = event.get("rssi_dbm")
        if type(age) is not int or age < 0 or age > frame["uptime_us"]:
            raise ValueError("Invalid event age")
        if type(rssi) not in (int, float) or not -127 <= rssi <= 20 or not math.isfinite(rssi):
            raise ValueError("Invalid RSSI")
        if not isinstance(event.get('manufacturer_hex'), str):
            raise ValueError("Invalid manufacturer hex")
        raw = bytes.fromhex(event["manufacturer_hex"])
        obs = decode_advertisement(raw[2:]) if raw[:2] == b"\xff\xff" else None
        if obs and age <= 1_000_000:
            previous = latest.get(obs["device_id"])
            if previous is None or age < previous[0]:
                latest[obs["device_id"]] = (age, {**obs, "rssi_dbm": rssi})
    return sent_utc + elapsed/2, [v[1] for v in latest.values()]


class SerialSource:
    def __init__(self, config, port, raw_path, serial_factory=None):
        self.config, self.port, self.raw_path = config, port, raw_path
        self.serial_factory = serial_factory
        self.error = "等待 XIAO USB 接收器"
        self.sequence = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._pending = None
        self._thread = None
        self.environment_enabled=False
        self.environment_supported=False
        self._environment=[]
        self._salt=secrets.token_bytes(32)
        self.identity_salt_path=(self.raw_path.parents[3]/'config/private/ble-id-salt.bin') if self.raw_path.parent.name=='usb' and self.raw_path.parent.parent.name=='raw' else None

    async def start(self):
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError("XIAO USB reader already running")
        if self.serial_factory is None:
            import serial  # Fail visibly if the optional dependency is missing.
        if self.identity_salt_path is not None:
            self._salt=identity_salt(self.identity_salt_path)
        self._stop.clear()
        with self._lock:
            self._pending = None
            self._environment = []
            self.environment_supported = False
            self.error = "等待 XIAO USB 接收器"
        self._thread = threading.Thread(target=self._worker, name="xiao-usb", daemon=True)
        self._thread.start()

    def _worker(self):
        request = 0
        try:
            if self.serial_factory is None:
                import serial
                factory = serial.Serial
            else:
                factory = self.serial_factory
            self.raw_path.parent.mkdir(parents=True, exist_ok=True)
            with self.raw_path.open("a", encoding="utf-8", buffering=1) as raw:
                while not self._stop.is_set():
                    try:
                        with factory(self.port, 115200, timeout=0.1, write_timeout=0.2) as device:
                            device.reset_input_buffer()
                            while not self._stop.is_set():
                                request = (request + 1) % (2**32)
                                device.reset_input_buffer()
                                sent_utc, started = time.time(), time.monotonic()
                                suffix=' ALL' if self.environment_enabled and self.environment_supported else ''
                                device.write(f"POLL {request}{suffix}\n".encode("ascii"))
                                line = device.read_until(b"\n", 32768)
                                elapsed = time.monotonic()-started
                                raw.write(json.dumps({"sent_utc": sent_utc, "received_utc": time.time(),
                                    "rtt_s": elapsed, "line": line.decode("utf-8", errors="replace")}, ensure_ascii=False)+"\n")
                                frame = json.loads(line)
                                timestamp, observations = decode_frame(frame, request, sent_utc, elapsed)
                                self.environment_supported='ambient-v1' in frame.get('capabilities',[])
                                ambient=decode_environment(frame,timestamp,self._salt) if self.environment_enabled else []
                                if abs(time.time()-(sent_utc+elapsed)) > 0.5:
                                    raise ValueError("Host UTC clock changed during USB request")
                                with self._lock:
                                    self._pending = (timestamp, observations, time.monotonic())
                                    self._environment.extend(ambient)
                                    self._environment=self._environment[-256:]
                                    self.error = "" if not frame['dropped'] else f"XIAO buffer overflow: {frame['dropped']}"
                                self._stop.wait(max(0, 0.5-elapsed))
                    except (OSError, ValueError, KeyError, TypeError) as error:
                        with self._lock:
                            self._pending = None
                            self._environment = []
                            self.error = f"XIAO USB: {type(error).__name__}: {error}"
                        self._stop.wait(1)
        except Exception as error:
            # Unexpected worker/file failures must never leave a healthy-looking API.
            with self._lock:
                self._pending = None
                self._environment = []
                self.error = f"XIAO reader stopped: {type(error).__name__}: {error}"

    def clear(self):
        with self._lock:
            self._pending = None
            self._environment=[]

    def environment_sample(self):
        with self._lock:
            value,self._environment=self._environment,[]
        return value

    def sample(self):
        with self._lock:
            pending, self._pending = self._pending, None
        if pending is None or time.monotonic()-pending[2] > 1.5:
            return None
        self.sequence += 1
        return {"schema_version": "1.0", "source": "physical", "scanner_id": self.config["scanner_id"],
                "timestamp": pending[0], "sequence": self.sequence, "observations": pending[1]}

    async def stop(self):
        self._stop.set()
        if self._thread:
            await asyncio.to_thread(self._thread.join, 3)
        with self._lock:
            self._pending = None
            self._environment = []
            self.environment_supported = False
            self.error = "XIAO USB reader stopped"
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError("XIAO USB reader did not stop within timeout")


def decode_environment(frame,timestamp,salt):
    """Other BLE is a separate discovery side channel, never v1 target observations."""
    latest={}
    for e in frame['events']:
        address=e.get('address')
        if not address:continue
        if not re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}',address):raise ValueError('Invalid BLE address')
        age=e['age_us']
        if age>1_000_000:continue
        key='BLE_'+hashlib.sha256(salt+address.lower().encode()).hexdigest()[:12]
        if key not in latest or age<latest[key][0]:latest[key]=(age,{'id':key,'rssi_dbm':e['rssi_dbm'],'timestamp':timestamp-age/1e6})
    return [v[1] for v in latest.values()]


def identity_salt(path):
    """Private persistent identity salt; never exported with the public run."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    try:
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:pass
    else:
        with os.fdopen(fd,'wb') as f:f.write(secrets.token_bytes(32));f.flush();os.fsync(f.fileno())
    value=path.read_bytes()
    if len(value)!=32:raise ValueError('Invalid private BLE identity salt')
    return value
