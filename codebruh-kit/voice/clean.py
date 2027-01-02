# The model often leaves a short "th"-like burst before the first word of a take, and sometimes one after the last. Cut them off.
import numpy as np
def prof(y,sr,h=.005):
    n=int(h*sr);r=np.sqrt(np.convolve(np.asarray(y,float)**2,np.ones(2*n)/(2*n),'same')[::n]);return 20*np.log10(r+1e-7)
def bounds(y,sr):
    """start and end (samples) of real speech in a take"""
    d=prof(y,sr);d-=np.percentile(d,97);on=d>-42;S=[];i=0
    while i<len(on):
        if on[i]:
            j=i
            while j<len(on) and on[j]:j+=1
            if S and i-S[-1][1]<14:S[-1][1]=j          # closer than 70 ms belongs together
            else:S.append([i,j])
            i=j
        else:i+=1
    a=0
    while a<len(S)-1 and S[a][0]<24 and (S[a][1]-S[a][0])<44 and S[a+1][0]-S[a][1]>=20:a+=1      # a burst in the first 120 ms of the take, shorter than 220 ms, then at least 100 ms of nothing
    b=len(S)-1
    while b>a and (S[b][1]-S[b][0])<36 and S[b][0]-S[b-1][1]>=50:b-=1
    n=int(.005*sr);return max(0,S[a][0]*n-int(.03*sr)),min(len(y),S[b][1]*n+int(.07*sr)),[(round(s[0]*.005,2),(s[1]-s[0])*5) for s in S[:a]+S[b+1:]]
def hush(y,sr):
    """silence small sounds (breaths, clicks) that stand alone in a pause: 110 ms or more after speech, 50 ms or more before it"""
    y=np.array(y,float);n=int(.005*sr);d=prof(y,sr);top=np.percentile(d,97);d-=top;on=d>-60;S=[];i=0
    while i<len(on):
        if on[i]:
            j=i
            while j<len(on) and on[j]:j+=1
            S.append([i,j,float(d[i:j].max())]);i=j
        else:i+=1
    loud=[s for s in S if s[2]>-20 or s[1]-s[0]>52];out=[]
    for s in S:
        if s in loud:continue
        p=max([q[1] for q in loud if q[1]<=s[0]],default=-99);f=min([q[0] for q in loud if q[0]>=s[1]],default=10**9)
        if s[0]-p>=22 and f-s[1]>=10:
            a,b=max(0,(s[0]-3)*n),min(len(y),(s[1]+3)*n);m=min(3*n,(b-a)//2);g=np.zeros(b-a);g[:m]=np.linspace(1,0,m);g[-m:]=np.linspace(0,1,m);y[a:b]*=g;out.append((round(s[0]*.005,2),(s[1]-s[0])*5,round(s[2])))
    return y,out
