"""Check the wallpaper on a fresh, temporary copy of the LiveTest API 35 AVD.
Usage from the tests directory: python -X utf8 -u phone35_hd.py path/to/app.apk
The running emulator uses its own user data, dedicated serial and ADB server.
No command selects another emulator or a physical phone.
"""
import zipfile
import json
import hashlib
import os
from pathlib import Path
import re
import socket
import subprocess as sp
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
SDK = ROOT / "sdk"
ADB = SDK / "platform-tools/adb.exe"
PORT = "5094"
SERIAL = "emulator-5592"
AVD = "Coverage35HD"
PKG = "local.wallpaper.liuying.twilight"
OUT = ROOT / "evidence35_hd" / "universal"
env = dict(os.environ, ANDROID_HOME=str(SDK), ANDROID_SDK_ROOT=str(SDK),
           ANDROID_USER_HOME=str(SDK/"home"), ANDROID_EMULATOR_HOME=str(SDK/"home"),
           ANDROID_ADB_SERVER_PORT=PORT, ADB_MDNS_AUTO_CONNECT="0")
env.pop("ADB_SERVER_SOCKET", None)
env.pop("ANDROID_SERIAL", None)
env["PATH"] = str(ADB.parent) + os.pathsep + env["PATH"]


def check_version(info):
    manifest = ET.parse(ROOT.parent / "project" / "AndroidManifest.xml").getroot()
    android = "{http://schemas.android.com/apk/res/android}"
    name = manifest.attrib[android + "versionName"]
    code = int(manifest.attrib[android + "versionCode"])
    fields = info.split()
    assert f"versionName={name}" in fields and f"versionCode={code}" in fields
    return name, code


def adb(*args, timeout=45, check=True, binary=False):
    result = sp.run([str(ADB), "-P", PORT, *args], cwd=ROOT, env=env, timeout=timeout,
                    stdout=sp.PIPE, stderr=sp.PIPE)
    if check and result.returncode != 0:
        raise RuntimeError((args, result.stdout[-400:], result.stderr[-400:]))
    return result.stdout if binary else result.stdout.decode("utf8", "replace").strip()


def device(*args, **kwargs):
    return adb("-s", SERIAL, *args, **kwargs)


def shell(*args, **kwargs):
    return device("shell", *args, **kwargs)


def focus():
    return next((s.strip() for s in shell("dumpsys", "window").splitlines()
                 if "mCurrentFocus=" in s), "")


def await_focus(in_app):
    last = ""
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        last = focus()
        if in_app and PKG in last and "Apply" in last:
            return last
        if (not in_app and "Window{" in last and PKG not in last and
                any(part in last.lower() for part in ("wallpaper", "picker", "preview"))):
            return last
        time.sleep(.35)
    raise RuntimeError("Unexpected focus: " + last)


def read_views():
    for _ in range(4):
        dump = shell("-tt", "uiautomator", "dump", "/dev/tty", check=False, timeout=24)
        start, end = dump.find("<hierarchy"), dump.rfind("</hierarchy>")
        if 0 <= start < end:
            return ET.fromstring(dump[start:end + len("</hierarchy>")])
        time.sleep(.6)
    raise RuntimeError("No UI hierarchy: " + dump[-350:])


def capture():
    raw = device("exec-out", "screencap", "-p", binary=True, timeout=30)
    assert raw.startswith(b"\x89PNG"), raw[:25]
    frame = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    assert frame is not None
    return frame


def save(name, frame):
    encoded = cv2.imencode(".png", frame)
    assert encoded[0]
    (OUT / (name + ".png")).write_bytes(encoded[1].tobytes())


def check_motion(name, width, height):
    start = time.monotonic()
    changes = []
    brightest = -1
    darkest = float("inf")
    prev = None
    duration = 12.8 if name in ("portrait", "small", "tall") else 4.5
    while time.monotonic() - start < duration or len(changes) < 5:
        if time.monotonic() - start > 35:
            raise RuntimeError("Screen capture too slow")
        frame = capture()
        if frame.shape[:2] != (height, width):
            save(name + "_wrong_size", frame)
            raise RuntimeError((frame.shape, width, height))
        # Exclude status, navigation and app controls when comparing frames.
        clip = frame[int(height*.22):int(height*.70), int(width*.25):int(width*.76)]
        small = cv2.resize(clip, (256, 224), interpolation=cv2.INTER_AREA)
        b, g, r = cv2.split(small.astype(np.int16))
        lit = int(((g > 138) & (b > 174) & (g - r > 41)).sum())
        if lit < darkest:
            darkest, dark = lit, frame
        if lit > brightest:
            brightest, light = lit, frame
        if prev is not None:
            changes.append(round(float(cv2.absdiff(small, prev).mean()), 3))
        prev = small
        time.sleep(.24)
    save(name + "_dim", dark)
    save(name + "_bright", light)
    print(name, "frame deltas", changes, "cyan samples", darkest, brightest)
    assert sum(change > .40 for change in changes) >= 3, "No moving preview: " + name
    return {"frame_deltas": changes, "cyan_min": darkest, "cyan_max": brightest}


def orientation(label, rotation, width, height):
    shell("wm", "user-rotation", "lock", str(rotation))
    time.sleep(2.5)
    await_focus(True)
    tree = read_views()
    assert tree.get("rotation") == "0", (label, tree.get("rotation"))
    ET.ElementTree(tree).write(OUT / (label + ".xml"), encoding="utf-8")
    nodes = [node for node in tree.iter("node") if node.get("package") == PKG]
    labels = [part for node in nodes for part in [node.get("text"), node.get("content-desc")] if part]
    print(label, width, height, labels)
    visible = " ".join(labels).lower()
    assert not any(s in visible for s in ["开启壁纸权限", "动态壁纸服务", "壁纸权限", "xiaomi",
                                          "redmi", "miui", "hyperos", "grant permission",
                                          "wallpaper permission", "live wallpaper service"]), labels
    buttons = [n for n in nodes if n.get("text", "").strip().lower() in
               ("设为动态壁纸", "set live wallpaper") and n.get("clickable") == "true"
               and n.get("enabled") == "true"]
    assert len(buttons) == 1, labels
    x1, y1, x2, y2 = map(int, re.findall(r"-?\d+", buttons[0].get("bounds")))
    assert 0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height, buttons[0].attrib
    def bounds(node):
        return tuple(map(int, re.findall(r"-?\d+", node.get("bounds"))))

    nav = [bounds(n) for n in nodes if n.get("resource-id") == "android:id/navigationBarBackground"]
    targets = [n for n in nodes if n.get("content-desc", "").lower() in ("pause preview", "暂停预览")]
    assert len(targets) == 1, labels
    for node in [buttons[0], targets[0]]:
        left, top, right, bottom = bounds(node)
        for a, b, c, d in nav:
            if max(a, left) < min(c, right) and max(b, top) < min(d, bottom):
                save(label + "_overlap", capture())
                raise AssertionError(("Control overlaps Android navigation bar", node.attrib, nav))
    print(label, "navigation bar", nav, "toggle", bounds(targets[0]), "apply", bounds(buttons[0]))
    result = check_motion(label, width, height)
    assert result["cyan_max"] - result["cyan_min"] > 500, "No flame pulse"
    result.update(navigation=nav, pause_button=bounds(targets[0]), apply_button=bounds(buttons[0]))
    assert PKG in focus()
    shell("input", "tap", str((x1+x2)//2), str((y1+y2)//2))
    await_focus(False)
    time.sleep(2.4)
    actual = focus()
    print(label, actual)
    picker_view = capture()
    save(label+"_picker", picker_view)
    result["system_preview"] = check_motion("picker_"+label, width, height)
    assert picker_view.shape[:2] == (height, width), picker_view.shape
    assert PKG not in actual and "Window{" in actual and "wallpaper" in actual.lower(), actual
    shell("input", "keyevent", "4")
    await_focus(True)
    time.sleep(1.5)
    returned = capture()
    save(label+"_return", returned)
    assert returned.shape[:2] == (height, width), returned.shape
    result.update(labels=labels, width=width, height=height, picker=actual)
    return result


def prepare_avd(folder):
    # Copy the hardware configuration only. Never attach any of LiveTest's user
    # data, caches, snapshots or encrypted writable partitions to the test VM.
    template = SDK / "home/avd/LiveTest.avd/config.ini"
    values = dict(tuple(part.strip() for part in line.split("=", 1))
                  for line in template.read_text(encoding="utf8").splitlines() if "=" in line)
    assert "android-35" in values["image.sysdir.1"] and values["AvdId"] == "LiveTest"
    values.update({"AvdId": AVD, "avd.ini.displayname": AVD, "hw.lcd.width": "1080",
                   "hw.lcd.height": "1920", "hw.lcd.density": "420"})
    avd = folder/(AVD+".avd")
    avd.mkdir()
    (avd / "config.ini").write_text("".join(f"{k} = {v}\n" for k, v in values.items()), encoding="utf8")
    (folder/(AVD+".ini")).write_text(f"avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-35\n",
                                     encoding="utf8")
    env["ANDROID_AVD_HOME"] = str(folder)


def test(apk):
    if not apk.is_file():
        raise FileNotFoundError(apk)
    with zipfile.ZipFile(apk) as archive:
        movies = sorted(name for name in archive.namelist() if name.endswith(".mp4"))
        assert movies == ["res/raw/loop.mp4"], movies
    OUT.mkdir(parents=True, exist_ok=True)
    for port in (int(PORT), 5592, 5593):
        with socket.socket() as s:
            s.settimeout(.3)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError("Occupied port " + str(port))
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="avd35HD_") as temp:
        folder = Path(temp).resolve()
        assert folder.parent == ROOT and folder.name.startswith("avd35HD_")
        prepare_avd(folder)
        emulator = None
        verified = False
        adb("--one-device",SERIAL,"start-server")
        try:
            with (OUT / "emu.log").open("wb") as log, (OUT / "emu.err").open("wb") as err:
                emulator = sp.Popen([str(SDK/"emulator/emulator.exe"), "-avd", AVD, "-port", "5592",
                                     "-no-window", "-no-snapshot", "-no-audio", "-no-boot-anim",
                                     "-gpu", "swiftshader_indirect", "-no-metrics", "-camera-back", "none",
                                     "-camera-front", "none"], env=env, cwd=ROOT,
                                    stdout=log, stderr=err, creationflags=sp.CREATE_NO_WINDOW)
            deadline = time.monotonic() + 200
            while True:
                if emulator.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("API 35 emulator failed to boot, see evidence directory")
                if device("get-state", timeout=10, check=False) == "device":
                    if device("emu", "avd", "name").splitlines()[0].strip() != AVD:
                        raise RuntimeError("Unexpected AVD, refusing to continue")
                    verified = True
                    if shell("getprop", "sys.boot_completed", check=False) == "1":
                        break
                time.sleep(1.3)
            assert shell("getprop", "ro.build.version.sdk") == "35"
            time.sleep(3)
            shell("input", "keyevent", "224")
            shell("wm", "dismiss-keyguard")
            assert not shell("pm", "path", PKG, check=False).startswith("package:")
            print("Fresh temporary Android 15 AVD", shell("wm", "size"), shell("wm", "density"))
            start = shell("date", "+%m-%d_%H:%M:%S.000").replace("_", " ")
            result = device("install", str(apk), timeout=120)
            assert "Success" in result, result
            info = shell("dumpsys", "package", PKG)
            check_version(info)
            print("Locale",shell("cmd","locale","set-app-locales",PKG,"--user","0","--locales","zh-CN",check=False))
            launch = shell("am", "start", "-W", "-n", PKG+"/.Apply")
            assert "Status: ok" in launch, launch
            print(launch)
            report = {"android": 35, "apk": apk.name, "sha256": hashlib.sha256(apk.read_bytes()).hexdigest(), "fresh_install": True,
                      "movies": movies, "portrait": orientation("portrait", 0, 1080, 1920)}
            shell("wm", "user-rotation", "lock", "1")
            time.sleep(2.5)
            await_focus(True)
            request = shell("wm", "user-rotation")
            assert "lock 1" in request, request
            actual_rotation = read_views().get("rotation")
            assert actual_rotation == "0", actual_rotation
            print("Requested", request, "Apply still portrait", actual_rotation)
            report["rotation_lock"] = dict(request=request, actual=actual_rotation,
                                           motion=check_motion("rotation_lock", 1080, 1920))
            shell("wm", "user-rotation", "lock", "0")
            for label, width, height, density in (("small",480,854,220), ("tall",720,1640,360)):
                shell("wm", "size", f"{width}x{height}")
                shell("wm", "density", str(density))
                time.sleep(3)
                report[label] = orientation(label, 0, width, height)
            records = device("logcat", "-d", "-T", start)
            video_log = [s for s in records.splitlines() if "TwilightPlayback" in s]
            print("Player diagnostics", video_log)
            (OUT / "playback.log").write_text("\n".join(video_log), encoding="utf8")
            report["loaded_media"] = sorted(set(s.split("Loading ")[1] for s in video_log if "Loading " in s))
            assert report["loaded_media"] == ["loop in app", "loop in service"], report
            assert not any(" W TwilightPlayback" in line for line in video_log), video_log
            errors = [s for s in records.splitlines() if "FATAL EXCEPTION" in s or "ANR in "+PKG in s or
                      (PKG in s and ("am_crash" in s or "Force finishing" in s))]
            assert not errors, errors
            report["crash_or_anr"] = False
            (OUT / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
            print("API 35 OK: fresh install, portrait lock, small and tall phones, playback, picker, return and crash checks passed.")
        finally:
            try:
                if emulator is not None and emulator.poll() is None:
                    if verified:
                        device("emu", "kill", check=False, timeout=15)
                    else:
                        emulator.terminate()
                    emulator.wait(timeout=40)
            finally:
                adb("kill-server", check=False, timeout=15)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: phone35_hd.py <path to APK>")
    test(Path(sys.argv[1]).resolve())
