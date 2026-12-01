import pathlib,sys,json,time,win32com.client,win32process
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
root=pathlib.Path(__file__).resolve().parents[1]
app=win32com.client.GetActiveObject('AutoCAD.Application.23.1')
pid=win32process.GetWindowThreadProcessId(app.HWND)[1]
if pid!=58644:raise RuntimeError('Unexpected CAD process '+str(pid))
(root/'owned-cad-pid.txt').write_text(str(pid))
print('OPEN ISOLATED COPY',flush=True)
if app.ActiveDocument.Name!='input.dwg':app.Documents.Open(str(root/'staging'/'input.dwg'),False)
for _ in range(30):
 try:
  if app.ActiveDocument.Name=='input.dwg' and app.GetAcadState().IsQuiescent:break
 except Exception:pass
 time.sleep(1)
else:raise RuntimeError('Staging document not ready')
doc=app.ActiveDocument
print('OPENED',doc.Name,flush=True)
doc.SendCommand('_.NETLOAD\n"E:/00DWG/P02-recovery-20261201/tools/NativeRecoverV2.dll"\nP02RECOVER\n')
print('RECOVERY COMMAND SUBMITTED',flush=True)
