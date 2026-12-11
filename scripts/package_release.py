"""Package only an explicitly selected, natively built PUBLIC executable.

Run after tests and PyInstaller. Re-extracts and executes the shipped launchers.
No publishing, dependency installation, profile reads or system changes.
"""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "4.0.1-red-genesis"
DOCS = (
    "README.md", "LEEME.md", "COMANDOS.md", "SECURITY.md", "PRIVACY.md",
    "COPYRIGHT", "LICENSE", "THIRD_PARTY_NOTICES.md",
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binary_check(exe, system):
    with exe.open("rb") as stream:
        header = stream.read(64)
        if system == "Windows":
            assert header[:2] == b"MZ", "Not a Windows PE"
            stream.seek(int.from_bytes(header[60:64], "little"))
            assert stream.read(6) == b"PE\0\0\x64\x86", "Not x64 PE"
        else:
            assert header[:6] == b"\x7fELF\x02\x01", "Not ELF64 little endian"
            assert header[18:20] == b"\x3e\x00", "Not x86_64 ELF"


def smoke(extracted, system, work):
    exe = extracted / ("k47sum070.exe" if system == "Windows" else "k47sum070")
    binary_check(exe, system)
    if system == "Linux":
        exe.chmod(0o755)
        (extracted / "run-linux.sh").chmod(0o755)
        commands = [[str(exe)], [str(extracted / "run-linux.sh")]]
    else:
        commands = [
            [str(exe)],
            ["cmd.exe", "/d", "/c", str(extracted / "MOSI-DEMO.cmd")],
            ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive",
             "-File", str(extracted / "MOSI-DEMO.ps1")],
        ]
    results = []
    for number, command in enumerate(commands):
        home = work / f"home-{number}"
        home.mkdir()
        report = home / "validation.json"
        env = dict(os.environ)
        env.update(
            HOME=str(home), USERPROFILE=str(home), LOCALAPPDATA=str(home / "local"),
            APPDATA=str(home / "config"), XDG_DATA_HOME=str(home / "data"),
            XDG_CONFIG_HOME=str(home / "config"), QT_QPA_PLATFORM="offscreen",
            QT_QPA_PLATFORMTHEME="basic",
        )
        subprocess.run(command + ["--smoke-test", "--intro", "0", "--validation-report", str(report)],
                       cwd=extracted, env=env, timeout=120, check=True)
        result = json.loads(report.read_text(encoding="utf-8"))
        assert result["ok"] and result["frozen"] and result["system"] == system
        results.append(result)
    return results


def main():
    system = platform.system()
    assert system in ("Linux", "Windows"), "Native Linux or Windows required"
    assert platform.machine().lower() in ("amd64", "x86_64")
    assert json.loads((ROOT / "edition.json").read_text())["edition"] == "public"
    name = f"MOSI-{VERSION}-{'Windows' if system == 'Windows' else 'Linux'}-x64"
    dist = ROOT / "dist"
    staged = dist / name
    staged.mkdir()  # Refuse to overwrite any existing package.
    exe = "k47sum070.exe" if system == "Windows" else "k47sum070"
    binary_check(dist / exe, system)
    files = [*DOCS, *(("MOSI-DEMO.cmd", "MOSI-DEMO.ps1") if system == "Windows" else ("run-linux.sh",))]
    shutil.copy2(dist / exe, staged / exe)
    for file in files:
        shutil.copy2(ROOT / file, staged / file)
    (staged / "PACKAGE.md").write_text(
        "# MOSI 4.0.1 PUBLIC RED GENESIS\n\n"
        "Offline responses are simulated, not generative AI. No Python installation required.\n"
        "Native automated tests and extracted-package smoke checks are required by CI.\n"
        "No manual desktop or physical sensor compatibility claim.\n"
        "Missing temperature/VRAM/GPU type: N/D; no temperature sensor: 4 FPS animation.\n"
        "Linux requires glibc >= 2.35 and an available Qt display backend.\n"
        "PC INFO stays local; do not publish screenshots containing IP/hostname/MAC.\n",
        encoding="utf-8")
    assert {p.name for p in staged.iterdir()} == {*files, exe, "PACKAGE.md"}
    if system == "Windows":
        archive = dist / (name + ".zip")
        assert not archive.exists()
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as package:
            for file in sorted(staged.iterdir()):
                package.write(file, f"{name}/{file.name}")
    else:
        archive = dist / (name + ".tar.gz")
        assert not archive.exists()
        with tarfile.open(archive, "x:gz") as package:
            package.add(staged, arcname=name)
    # Extract only our just-created archive into a new temporary directory.
    with tempfile.TemporaryDirectory(prefix="mosi-package-", dir=dist) as directory:
        work = Path(directory)
        if system == "Windows":
            with zipfile.ZipFile(archive) as package:
                package.extractall(work)
        else:
            with tarfile.open(archive) as package:
                package.extractall(work, filter="data")
        extracted = work / name
        for file in staged.iterdir():
            assert digest(file) == digest(extracted / file.name), file.name
        checks = smoke(extracted, system, work)
    (dist / f"SHA256SUMS-{system}.txt").write_text(f"{digest(archive)}  {archive.name}\n", encoding="ascii")
    receipt = {
        "version": VERSION, "system": system, "binary_format": "PE x64" if system == "Windows" else "ELF x86_64",
        "archive": archive.name, "sha256": digest(archive),
        "files": sorted(p.name for p in staged.iterdir()), "launcher_checks": checks,
        "source_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    }
    (dist / f"VALIDATION-{system}.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
