"""Fresh installation, wallpaper assignment and two loop checks in a temporary Live36 AVD."""
import sys
from pathlib import Path
import time, re, os, json, hashlib, tempfile, socket, subprocess as sp, zipfile
import numpy as np
import phone35_hd as dev

ROOT=dev.ROOT
SDK=dev.SDK
dev.PORT="5088"
dev.SERIAL="emulator-5582"
dev.AVD="FireflyHD36"
dev.OUT=ROOT/"evidence36_hd"
dev.env["ANDROID_ADB_SERVER_PORT"]=dev.PORT
shell=dev.shell
PKG=dev.PKG

def click_text(*options):
    tree=dev.read_views()
    texts=[s.get("text","").strip().lower() for s in tree.iter("node") if s.get("text")]
    print("screen:",texts,flush=True)
    for node in tree.iter("node"):
        if node.get("text","").strip().lower() in options:
            x,y,r,b=map(int,re.findall(r"\d+",node.get("bounds")))
            shell("input","tap",str((x+r)//2),str((y+b)//2))
            time.sleep(1.2)
            return
    raise RuntimeError((options,texts))

def both():
    assert any("mWhich=3" in entry and PKG+"/"+PKG+".Twilight" in entry
               for entry in re.split(r"(?m)^\s*User \d+: id=",shell("dumpsys","wallpaper")))

def sample(mode):
    def check():
        if mode=="lock": assert "isKeyguardShowing=true" in shell("dumpsys","window")
        else: assert "launcher" in dev.focus().lower(),dev.focus()
        both()
    check()
    init=time.monotonic()
    hist=[]
    peak=-1
    while time.monotonic()-init < 27:
        if mode=="lock" and len(hist)%4==0: shell("input","keyevent","224")
        frame=dev.capture()
        assert frame.shape[:2]==(1600,720)
        roi=frame[826:965,405:539].astype("int16")
        green=roi[:,:,1]
        score=int(np.count_nonzero((green>95)&(green-roi[:,:,2]>46)))
        hist.append((round(time.monotonic()-init,2),score))
        if score>peak:
            peak=score
            best=frame
        time.sleep(max(0,init+len(hist)*.58-time.monotonic()))
    dev.save(mode+"_bright",best)
    check()
    peaks=[]
    for t,e in hist:
        if e>3000 and (not peaks or t-peaks[-1]>6): peaks.append(t)
    print(mode,"bright phases",peaks,flush=True)
    assert any(9.0<=r-l<=13.0 and any(l<t<r and e<300 for t,e in hist)
               for l,r in zip(peaks,peaks[1:])),hist
    return {"bright_phases":peaks,"samples":len(hist)}

def run(apk):
    assert not shell("pm","path",PKG,check=False).startswith("package:")
    assert "Success" in dev.device("install",str(apk),timeout=120)
    info=shell("dumpsys","package",PKG)
    assert "versionName=1.0" in info and "versionCode=1 " in info
    print("Fresh install 1.0 (1) OK")
    assert "Status: ok" in shell("am","start","-W","-n",PKG+"/.Apply")
    time.sleep(3)
    dev.await_focus(True)
    dev.save("app",dev.capture())
    click_text("set live wallpaper","设为动态壁纸")
    dev.await_focus(False)
    time.sleep(2)
    dev.save("picker",dev.capture())
    click_text("set wallpaper","设置壁纸")
    click_text("home screen and lock screen","home and lock screens","主屏幕和锁定屏幕")
    time.sleep(2)
    shell("input","keyevent","3")
    time.sleep(2)
    report={"apk":apk.name,"sha256":hashlib.sha256(apk.read_bytes()).hexdigest(),
            "api":36,"versionCode":1,"versionName":"1.0","fresh_install":True,
            "home":sample("home")}
    shell("locksettings","set-disabled","false")
    shell("input","keyevent","223")
    time.sleep(2)
    shell("input","keyevent","224")
    time.sleep(1)
    report["lock"]=sample("lock")
    logs=dev.device("logcat","-d").splitlines()
    player=[s for s in logs if "TwilightPlayback" in s]
    print("Player",player,flush=True)
    names=sorted(set(s.split("Loading ")[1] for s in player if "Loading " in s))
    assert names==["loop in app","loop in service"]
    report["loaded_media"]=names
    assert not any(" W TwilightPlayback" in line for line in player)
    assert not any("ANR in "+PKG in line or "am_crash" in line and PKG in line or
                   "FATAL EXCEPTION" in line for line in logs)
    (dev.OUT/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("PASS API 36 fresh install, home and lock loops")

def prepare_avd(folder):
    template = SDK/"home/avd/Live36.avd/config.ini"
    values=dict(tuple(x.strip() for x in s.split("=",1))
                for s in template.read_text(encoding="utf8").splitlines() if "=" in s)
    assert "android-36" in values["image.sysdir.1"] and values["AvdId"]=="Live36"
    values.update({"AvdId":dev.AVD,"avd.ini.displayname":dev.AVD,"hw.lcd.width":"720",
                   "hw.lcd.height":"1600","hw.lcd.density":"320"})
    avd=folder/(dev.AVD+".avd")
    avd.mkdir()
    (avd/"config.ini").write_text("".join(f"{k} = {v}\n" for k,v in values.items()),encoding="utf8")
    (folder/(dev.AVD+".ini")).write_text(f"avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-36\n",encoding="utf8")
    dev.env["ANDROID_AVD_HOME"]=str(folder)

def main(apk):
    assert apk.is_file()
    dev.OUT.mkdir(exist_ok=True)
    for port in (5088,5582,5583):
        with socket.socket() as s:
            s.settimeout(.25)
            if s.connect_ex(("127.0.0.1",port))==0: raise RuntimeError("Port busy")
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="avd36hd_") as temp:
        prepare_avd(Path(temp))
        dev.adb("--one-device",dev.SERIAL,"start-server")
        emu=None
        verified=False
        try:
            with (dev.OUT/"emu.log").open("wb") as log:
                emu=sp.Popen([str(SDK/"emulator/emulator.exe"),"-avd",dev.AVD,"-port","5582",
                    "-no-window","-no-snapshot","-no-audio","-no-boot-anim","-gpu","swiftshader_indirect",
                    "-no-metrics","-camera-back","none","-camera-front","none"],cwd=ROOT,
                    env=dev.env,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW)
            deadline=time.monotonic()+190
            while time.monotonic()<deadline and emu.poll() is None:
                if dev.device("get-state",timeout=10,check=False)=="device":
                    assert dev.device("emu","avd","name").splitlines()[0].strip()==dev.AVD
                    verified=True
                    if shell("getprop","sys.boot_completed",check=False)=="1": break
                time.sleep(1.2)
            else: raise RuntimeError("AVD boot failed")
            assert shell("getprop","ro.build.version.sdk")=="36"
            time.sleep(3)
            shell("input","keyevent","224")
            shell("wm","dismiss-keyguard")
            run(apk)
        finally:
            try:
                if emu is not None and emu.poll() is None:
                    if verified: dev.device("emu","kill",check=False,timeout=15)
                    else: emu.terminate()
                    emu.wait(timeout=35)
            finally: dev.adb("kill-server",check=False,timeout=15)

if __name__=="__main__": main(Path(sys.argv[1]).resolve())
