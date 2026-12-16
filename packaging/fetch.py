from pathlib import Path
import sys,subprocess,hashlib,concurrent.futures
Path("downloads").mkdir(exist_ok=True)
from pbs_installer import get_download_link

def runtime(os):
    version,(url,sha)=get_download_link("3.13.18", "x86_64",os)
    dest=Path("downloads")/(os+".tar.gz")
    if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest()!=sha:
        subprocess.run(["curl","-fLsS","--retry","3","--connect-timeout","20","--max-time","180",url,"-o",str(dest)],check=True)
    assert hashlib.sha256(dest.read_bytes()).hexdigest()==sha
    print(os,"python runtime OK",flush=True)
def wheels(os):
    platforms = ["win_amd64"] if os=="windows" else ["manylinux_2_28_x86_64","manylinux_2_17_x86_64","manylinux2014_x86_64","manylinux1_x86_64"]
    args = [val for plat in platforms for val in ("--platform",plat)]
    subprocess.run([sys.executable,"-m","pip","download","--disable-pip-version-check","--no-cache-dir","--timeout","55","--progress-bar","off","--only-binary=:all:","-d","downloads/"+os,"--python-version","313","--implementation","cp","--abi","cp313",*args,"PyQt6==6.7.1","PyQt6-Qt6==6.7.3","QtAwesome==1.3.1","QtPy==2.4.3","PyQt6-sip==13.13.1","packaging==26.4"],check=True)
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    jobs=[pool.submit(fn,os) for os in ["linux","windows"] for fn in (wheels,runtime)]
    for j in concurrent.futures.as_completed(jobs):
        j.result()

