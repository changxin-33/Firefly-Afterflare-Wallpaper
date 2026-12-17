"""Build the Java live wallpaper with Android SDK tools and the Python standard library."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
APP = ROOT / "project"
EXT = ".exe" if os.name == "nt" else ""


def run(*cmd):
    subprocess.run([str(x) for x in cmd], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, default=os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT"))
    parser.add_argument("--jdk", type=Path, default=os.getenv("JAVA_HOME"))
    parser.add_argument("--tools", type=Path, help="Directory containing aapt2, zipalign and lib/d8.jar")
    parser.add_argument("--platform", type=Path, help="Path to Android 36 android.jar")
    parser.add_argument("--keystore", type=Path, help="Sign using apksigner with an interactive password prompt")
    parser.add_argument("--alias", help="Alias if your keystore has multiple keys")
    parser.add_argument("--out", type=Path, default=ROOT / "out")
    args = parser.parse_args()
    if not args.jdk:
        parser.error("Set JAVA_HOME or use --jdk to specify a JDK 17 directory")
    if not args.sdk and not (args.tools and args.platform):
        parser.error("Set ANDROID_HOME or supply --sdk, or supply both --platform and --tools")
    if args.alias and not args.keystore:
        parser.error("--alias requires --keystore")
    java = args.jdk / "bin" / ("java" + EXT)
    javac = args.jdk / "bin" / ("javac" + EXT)
    jar = args.platform or args.sdk / "platforms/android-36/android.jar"
    tools = args.tools
    if not tools:
        installs = [p for p in (args.sdk / "build-tools").glob("*") if p.name.replace(".", "").isdigit()]
        if not installs:
            parser.error("Install Android SDK Build-Tools or specify --tools")
        tools = max(installs, key=lambda p: tuple(int(x) for x in p.name.split(".")))
    aapt2 = tools / ("aapt2" + EXT)
    align = tools / ("zipalign" + EXT)
    d8 = tools / "lib/d8.jar"
    signer = tools / "lib/apksigner.jar"
    video = APP / "res/raw/loop.mp4"
    if set((APP / "res").rglob("*.mp4")) != {video}:
        parser.error("The only video must be res/raw/loop.mp4")
    needed = [java, javac, jar, aapt2, align, d8, video]
    if args.keystore:
        needed.extend([args.keystore, signer])
    for path in needed:
        if not path.is_file():
            parser.error(f"Missing file {path}")
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="liuying-") as tmp:
        work = Path(tmp)
        # Some Windows SDK binaries cannot read Chinese characters in resource paths.
        source = work / 'project'
        shutil.copytree(APP, source)
        if not str(jar).isascii():
            jar = Path(shutil.copyfile(jar, work / 'android.jar'))
        gen, classes, dex = (work / x for x in ("gen", "classes", "dex"))
        for directory in (gen, classes, dex):
            directory.mkdir()
        resources = work / "resources.zip"
        base = work / "base.apk"
        apk = work / "unsigned.apk"
        run(aapt2, "compile", "--dir", source / "res", "-o", resources)
        run(aapt2, "link", "-I", jar, "--manifest", source / "AndroidManifest.xml",
            "--java", gen, "-0", "mp4", "-o", base, resources)
        run(javac, "-encoding", "UTF-8", "--release", "8", "-cp", jar, "-d", classes,
            *(source / "src").rglob("*.java"), *gen.rglob("*.java"))
        run(java, "-cp", d8, "com.android.tools.r8.D8", "--release", "--min-api", "23",
            "--lib", jar, "--output", dex, *classes.rglob("*.class"))
        with zipfile.ZipFile(base, "a") as archive:
            archive.write(dex / "classes.dex", "classes.dex")
        run(align, "-f", "4", base, apk)
        if args.keystore:
            signed = work / "signed.apk"
            alias = ["--ks-key-alias", args.alias] if args.alias else []
            run(java, "-jar", signer, "sign", "--ks", args.keystore, *alias,
                "--v4-signing-enabled", "false", "--out", signed, apk)
            run(java, "-jar", signer, "verify", "--verbose", "--print-certs", signed)
            apk = signed
        run(align, "-c", "4", apk)
        with zipfile.ZipFile(apk) as archive:
            if archive.testzip():
                raise ValueError("APK archive check failed")
            if [p for p in archive.namelist() if p.endswith(".mp4")] != ["res/raw/loop.mp4"]:
                raise ValueError("Unexpected APK video resources")
            item = archive.getinfo("res/raw/loop.mp4")
            if item.compress_type != zipfile.ZIP_STORED or archive.read(item) != video.read_bytes():
                raise ValueError("APK video does not match loop.mp4")
        version = ET.parse(APP / "AndroidManifest.xml").getroot().attrib[
            "{http://schemas.android.com/apk/res/android}versionName"]
        suffix = "" if args.keystore else "-unsigned"
        dst = args.out / f"Firefly-Afterflare-Wallpaper-v{version}{suffix}.apk"
        shutil.copyfile(apk, dst)
        print("Built", dst)


if __name__ == "__main__":
    main()
