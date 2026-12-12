import ls_common as c, time
t=time.time(); d=c.load()
n=sum(len(c.reqs(s)) for s in d); tot=sum(e["cost"] for s in d for e in c.reqs(s))
print(len(d),"files",n,"requests in window, $%.2f"%tot, "%.0fs"%(time.time()-t))
