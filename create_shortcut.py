"""
TaskFlow Desktop Shortcut Generator
Creates a custom branded TaskFlow.lnk on the user's Desktop.
"""

import os
import sys
import subprocess

def create_desktop_shortcut():
    project_dir = os.path.dirname(os.path.abspath(__file__))
    main_py = os.path.join(project_dir, 'main.py')
    icon_path = os.path.join(project_dir, 'static', 'taskflow.ico')
    
    # Locate pythonw.exe or python.exe
    python_exe = sys.executable
    pythonw_exe = python_exe.replace('python.exe', 'pythonw.exe')
    target_exe = pythonw_exe if os.path.exists(pythonw_exe) else python_exe
    
    # Target all desktop locations (Standard Desktop, OneDrive Desktop, WScript Desktop)
    user_home = os.path.expanduser('~')
    desktop_dirs = set()
    desktop_dirs.add(os.path.join(user_home, 'Desktop'))
    
    onedrive_desktop = os.path.join(user_home, 'OneDrive', 'Desktop')
    if os.path.exists(onedrive_desktop):
        desktop_dirs.add(onedrive_desktop)
        
    created_count = 0
    for d_dir in desktop_dirs:
        if not os.path.exists(d_dir):
            try:
                os.makedirs(d_dir, exist_ok=True)
            except Exception:
                continue
        shortcut_path = os.path.join(d_dir, 'TaskFlow.lnk')
        
        vbs_content = f'''
Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = "{shortcut_path}"
Set oLink = oWS.CreateShortcut(sLinkFile)
oLink.TargetPath = "{target_exe}"
oLink.Arguments = """{main_py}"""
oLink.WorkingDirectory = "{project_dir}"
oLink.IconLocation = "{icon_path},0"
oLink.Description = "TaskFlow - Workspace & Task Management System"
oLink.Save
'''
        vbs_file = os.path.join(project_dir, f'make_shortcut_{created_count}.vbs')
        with open(vbs_file, 'w', encoding='utf-8') as f:
            f.write(vbs_content)
            
        try:
            subprocess.run(['cscript', '//nologo', vbs_file], check=True)
            print(f"[+] Successfully created desktop shortcut: {shortcut_path}")
            created_count += 1
        except Exception as e:
            print(f"[!] Warning: Failed creating shortcut at {shortcut_path}: {e}")
        finally:
            if os.path.exists(vbs_file):
                os.remove(vbs_file)
                
    print(f"[+] Shortcut creation complete. Target: {target_exe} \"{main_py}\"")

if __name__ == '__main__':
    create_desktop_shortcut()

