import sys,cv2,numpy as np
from rembg import new_session, remove
from PIL import Image
s=new_session(sys.argv[1])
for f in sys.argv[2:]:
    im=Image.open(f).convert("RGB")
    out=remove(im,session=s,post_process_mask=True)
    out.save(f.rsplit(".",1)[0]+"_cut.png"); print("cut",f,flush=True)
