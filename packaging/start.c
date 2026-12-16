/* Native, relocatable launcher. No external Python or shell needed. */
#ifdef _WIN32
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>
static wchar_t root[32768], exe[32768], cmd[32768];
int WINAPI WinMain(HINSTANCE current,HINSTANCE previous,LPSTR args,int show) {
    DWORD n = GetModuleFileNameW(NULL, root, 32768);
    if (!n || n >= 16000) return 1;
    wchar_t *slash = wcsrchr(root,L'\\');
    if (!slash) return 1;
    *slash=0;
    swprintf(exe,32768,L"%ls\\runtime\\pythonw.exe",root);
    swprintf(cmd,32768,L"\"%ls\" -I -B -S \"%ls\\planner\\launch.py\"",exe,root);
    STARTUPINFOW si = {0};
    si.cb = sizeof(si);
    PROCESS_INFORMATION pi = {0};
    if (!CreateProcessW(exe,cmd,NULL,NULL,FALSE,0,NULL,root,&si,&pi)) {
        MessageBoxW(NULL,L"Extract the complete ZIP before running Student Planner.",L"Student Planner",MB_OK|MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    WaitForSingleObject(pi.hProcess,INFINITE);
    DWORD code=1;
    GetExitCodeProcess(pi.hProcess,&code);
    CloseHandle(pi.hProcess);
    return code;
}
#else
#include <unistd.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    char path[PATH_MAX+1],exe[PATH_MAX+64],script[PATH_MAX+64];
    ssize_t n=readlink("/proc/self/exe",path,PATH_MAX);
    if (n<0 || n>=PATH_MAX) return 1;
    path[n]=0;
    char *slash=strrchr(path,'/');
    if (!slash) return 1;
    *slash=0;
    snprintf(exe,sizeof exe,"%s/runtime/bin/python3.13",path);
    snprintf(script,sizeof script,"%s/planner/launch.py",path);
    execl(exe,exe,"-I","-B","-S",script,(char*)0);
    perror("Student Planner");
    return 1;
}
#endif
