# PyInstaller onedir untuk Windows. Data desa disimpan di luar paket.
from PyInstaller.utils.hooks import collect_data_files

datas = [("assets", "assets")]
for package in ("customtkinter", "reportlab"):
    datas += collect_data_files(package)
datas += collect_data_files("tkinterdnd2", includes=["tkdnd/win-x64*/*.tcl", "tkdnd/win-x64*/*.dll"])

a = Analysis(
    ["main.py"],
    datas=datas,
    hiddenimports=[
        "matplotlib.backends.backend_tkagg", "sqlalchemy.dialects.sqlite",
        "_argon2_cffi_bindings", "resvg_py.resvg_py",
    ],
    hooksconfig={"matplotlib": {"backends": ["TkAgg"]}},
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="KasDesa",
          console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="KasDesa", upx=False)
