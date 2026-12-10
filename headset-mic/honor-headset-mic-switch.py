#!/usr/bin/python3
"""Auto-switch default PipeWire input between built-in DMIC (Mic1) and 3.5mm headset (Mic2).

UCM2 on sof-hda-dsp marks both Mic1 and Mic2 with unknown availability, so
WirePlumber does not switch to Mic2 when a 3.5mm headset is plugged in.
However, UCM2 switches the output sink to HiFi__Headphones__sink on jack plug.
This daemon watches `pactl subscribe` and switches the default source between
Mic1 and Mic2 accordingly, without touching Bluetooth/USB microphones.
"""
import os
import subprocess
import sys
import threading
import time

DEBOUNCE_SEC = 0.4
ENV = {**os.environ, "LC_ALL": "C"}
OSD_TRIGGER_PATH = os.path.join(
    os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"),
    "honor-dra-osd",
)
IS_RU = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").startswith("ru")
HP_SINK = "alsa_output.pci-0000_00_1f.3-platform-skl_hda_dsp_generic.HiFi__Headphones__sink"
MIC1_SOURCE = "alsa_input.pci-0000_00_1f.3-platform-skl_hda_dsp_generic.HiFi__Mic1__source"
MIC2_SOURCE = "alsa_input.pci-0000_00_1f.3-platform-skl_hda_dsp_generic.HiFi__Mic2__source"


def run(args):
    return subprocess.run(args, capture_output=True, text=True, timeout=5, env=ENV)


def emit_osd(icon, text):
    try:
        with open(OSD_TRIGGER_PATH, "w") as f:
            f.write(f"{icon}\t{text}\t{time.time_ns()}\n")
    except OSError as e:
        print(f"emit_osd error: {e}", flush=True)


def sync_source(last_plugged):
    sinks = run(["pactl", "list", "short", "sinks"]).stdout
    sources = run(["pactl", "list", "short", "sources"]).stdout
    if MIC1_SOURCE not in sources or MIC2_SOURCE not in sources:
        return last_plugged

    plugged = HP_SINK in sinks
    if plugged == last_plugged:
        return last_plugged

    cur = run(["pactl", "get-default-source"]).stdout.strip()
    if plugged and cur == MIC1_SOURCE:
        run(["pactl", "set-default-source", MIC2_SOURCE])
        print(f"headset plugged -> default source: {MIC2_SOURCE}", flush=True)
        if last_plugged is not None:
            emit_osd("audio-input-microphone-symbolic",
                     "Микрофон: Гарнитура" if IS_RU else "Mic: Headset")
    elif not plugged and cur == MIC2_SOURCE:
        run(["pactl", "set-default-source", MIC1_SOURCE])
        print(f"headset unplugged -> default source: {MIC1_SOURCE}", flush=True)
        if last_plugged is not None:
            emit_osd("audio-input-microphone-symbolic",
                     "Микрофон: Встроенный" if IS_RU else "Mic: Built-in")
    return plugged


def main():
    if "--once" in sys.argv:
        sync_source(None)
        return

    try:
        if not os.path.exists(OSD_TRIGGER_PATH):
            with open(OSD_TRIGGER_PATH, "w") as f:
                f.write("")
    except OSError:
        pass

    state = {"last_plugged": None, "timer": None}
    lock = threading.Lock()

    def do_sync():
        with lock:
            state["timer"] = None
            state["last_plugged"] = sync_source(state["last_plugged"])

    def schedule_sync():
        with lock:
            if state["timer"] is not None:
                state["timer"].cancel()
            t = threading.Timer(DEBOUNCE_SEC, do_sync)
            t.daemon = True
            t.start()
            state["timer"] = t

    while True:
        try:
            do_sync()
            proc = subprocess.Popen(
                ["pactl", "subscribe"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                env=ENV,
            )
            for line in proc.stdout:
                if any(k in line for k in (" sink ", " card ", " on sink", " on card")):
                    schedule_sync()
            proc.wait()
        except Exception as e:
            print(f"subscribe error: {e}", flush=True)
        with lock:
            if state["timer"] is not None:
                state["timer"].cancel()
                state["timer"] = None
        time.sleep(2)


if __name__ == "__main__":
    main()
