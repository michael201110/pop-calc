"""Read-only Windows development-machine memory/disk snapshot, not ESP32 data."""
import ctypes
import datetime
import json
from pathlib import Path
import shutil


class MemoryStatus(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load_percent',ctypes.c_ulong)]+[
        (name,ctypes.c_ulonglong) for name in ('total_physical','available_physical',
        'total_commit','available_commit','total_virtual','available_virtual','reserved')]


if __name__=='__main__':
    state=MemoryStatus();state.length=ctypes.sizeof(state)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state))
    report={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'scope':'Windows development laptop only; not calculator memory',
            'load_percent':state.load_percent,'available_physical_bytes':state.available_physical,
            'available_commit_bytes':state.available_commit,
            'disk_free_bytes':{drive:shutil.disk_usage(drive).free for drive in ('C:/','D:/')}}
    target=Path(__file__).resolve().parents[1]/'hardware/validation/phase27-continuation/resource-pressure.json'
    history=json.loads(target.read_text()) if target.exists() else []
    history.append(report);target.write_text(json.dumps(history[-16:],indent=2)+'\n')
    print(json.dumps(report))
