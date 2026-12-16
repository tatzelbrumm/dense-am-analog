import subprocess, numpy as np
G=[(1,10),(2,20),(10,10),(2,200),(20,2),(50,50)]
res={}
for s in range(1,301):
    lines=["mc",".lib cornerRES.lib res_typ_mismatch",f".options seed={s}","V1 a 0 0.01"]
    for i,(w,l) in enumerate(G):
        for d in ["rhigh","rppd","rsil"]:
            lines.append(f"X{d}{i} a 0 0 {d} w={w}u l={l}u mm_ok=1")
    lines+=[".control","op"]
    lines+=[f"echo RES {d} {i} $&@n.x{d}{i}.nr1[r_dc]" for i in range(len(G)) for d in ["rhigh","rppd","rsil"]]
    lines+=[".endc",".end"]
    open("m2.cir","w").write("\n".join(lines)+"\n")
    o=subprocess.run(["ngspice","-b","m2.cir"],capture_output=True,text=True).stdout
    for l in o.splitlines():
        if l.startswith("RES"):
            _,d,i,r=l.split(); res.setdefault((d,int(i)),[]).append(float(r))
out=[]
for d in ["rhigh","rppd","rsil"]:
    sig=np.array([np.std(res[(d,i)])/np.mean(res[(d,i)]) for i in range(len(G))])*100
    X=np.array([[1/(w*l),1/w**2,1/l**2] for w,l in G]); c,*_=np.linalg.lstsq(X,sig**2,rcond=None)
    print(d,"sigma% per geometry",np.round(sig,4),"fit A[%um],Bw,Bl[%um]",np.round(np.sqrt(np.abs(c)),4),"signs",np.sign(c))
