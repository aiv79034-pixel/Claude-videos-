# brings a cloned line to the tone and pace of the recording: match_tone(wave) and pace(wave, factor)
import numpy as np,librosa,scipy.signal as ss,subprocess,soundfile as sf
SR=24000
def curve(w):
    S=(np.abs(librosa.stft(w,n_fft=2048))**2).mean(1);S=np.convolve(np.log10(S+1e-12),np.ones(41)/41,'same')*10;return S
def eq(ref,sample,limit=8):
    q=librosa.fft_frequencies(sr=SR,n_fft=2048);d=curve(ref)-curve(sample);d-=d[(q>300)&(q<2400)].mean();d=np.clip(d,-4,limit);d[q>11000]=0;d[q<80]=0;return ss.firwin2(801,q/(SR/2),10**(d/20))
def tone(w,h): return ss.fftconvolve(w,h,'same')
def pace(w,k):
    sf.write('_a.wav',w,SR);subprocess.run(['ffmpeg','-y','-v','error','-i','_a.wav','-af',f'rubberband=tempo={k}:formant=preserved','_b.wav'],check=True);return librosa.load('_b.wav',sr=SR)[0]
