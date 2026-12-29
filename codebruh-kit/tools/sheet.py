import sys;from PIL import Image
o,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);L=[Image.open(f).convert('RGB') for f in sys.argv[4:]];h=round(w*L[0].height/L[0].width);r=-(-len(L)//c);S=Image.new('RGB',(c*w,r*h))
for i,m in enumerate(L):S.paste(m.resize((w,h),Image.LANCZOS),(i%c*w,i//c*h))
S.save(o,quality=90)
