import json,subprocess,time,os
m=json.load(open("commons_meta.json"))
for rnd in range(30):
    left=[a for a in m if not (os.path.exists(a["name"]+os.path.splitext(a["url"].split("?")[0])[1]) and os.path.getsize(a["name"]+os.path.splitext(a["url"].split("?")[0])[1])>2000)]
    if not left: print("all done",flush=True); break
    for a in left:
        fn=a["name"]+os.path.splitext(a["url"].split("?")[0])[1]
        r=subprocess.run(["curl","-sfL","-m","120","-A","DocEditTest/1.0 (archival research script)","-o",fn,a["url"]])
        if r.returncode==0 and os.path.getsize(fn)>2000: print("ok",fn,flush=True)
        else:
            if os.path.exists(fn): os.remove(fn)
            break  # back off after first failure
        time.sleep(5)
    time.sleep(90)
