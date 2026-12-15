// Native Win64 launcher. No external interpreter or PATH lookup.
typedef unsigned short W;
typedef unsigned int U;
typedef void *P;
typedef struct {
    U cb;
    W *reserved, *desktop, *title;
    U x,y,xsize,ysize,xcount,ycount,fill,flags;
    unsigned short show, reserved2;
    P extra, in, out, err;
} Startup;
typedef struct {P process,thread; U pid,tid;} Process;
extern U GetModuleFileNameW(P,W*,U);
extern int CreateProcessW(W*,W*,P,P,int,U,P,W*,Startup*,Process*);
extern int MessageBoxW(P,const W*,const W*,U);
extern void ExitProcess(U) __attribute__((noreturn));
extern int CloseHandle(P);
static W root[32768], executable[32768], cmd[32768];
static Startup startup;
static Process proc;
static const W suffix[]=L"runtime\\pythonw.exe";
void start(void){
    U n=GetModuleFileNameW(0,root,32768);
    if(!n || n>32600) goto error;
    while(n && root[n-1]!='\\') --n;
    if(!n) goto error;
    root[n]=0;
    for(U i=0;i<n;i++) executable[i]=root[i];
    for(U i=0;suffix[i];i++) executable[n++]=suffix[i];
    cmd[0]='"';
    for(U i=0;i<n;i++) cmd[i+1]=executable[i];
    const W tail[]=L"\" runtime\\daypin.py";
    for(U i=0;tail[i];i++) cmd[n+1+i]=tail[i];
    startup.cb=sizeof(startup);
    if(CreateProcessW(executable,cmd,0,0,0,0,0,root,&startup,&proc)){
        CloseHandle(proc.thread);
        CloseHandle(proc.process);
        ExitProcess(0);
    }
error:
    MessageBoxW(0,L"Please extract the entire Daypin folder before launching.",L"Daypin",16);
    ExitProcess(1);
}
