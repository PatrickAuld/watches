"""Bake Skyfall's WFF textures. Requires numpy, scipy and Pillow."""
import numpy as np
from scipy.ndimage import zoom
from PIL import Image

rng = np.random.default_rng(713)
def noise(h,w):
    return zoom(rng.normal(size=(h,w)), (450/h,450/w))
def clip(t):
    return np.clip(t,0,1)
def color(s):
    return np.array([bytes_rgb(c) for c in s.split()])
def bytes_rgb(c):
    return list(bytes.fromhex(c))
def ramp(t,s):
    a=color(s)
    return np.stack([np.interp(t,np.linspace(0,1,len(a)),v) for v in a.T],-1)
def save(name,a,alpha=None):
    if alpha is not None:
        a=np.dstack([a,255*clip(alpha)])
    Image.fromarray(a.clip(0,255).astype('uint8')).save('assets/'+name+'.webp',quality=92)
def mix(a,b,t):
    return a+(b-a)*clip(t)[...,None]

y,x=np.mgrid[:450,:450]
n=noise(6,6)*.55+noise(14,15)*.28+noise(33,35)*.14+noise(77,70)*.07
r=np.hypot(x-225,y-225)/225
dust=rng.random(x.shape)
light=.28+.53*(1-y/450)+.09*n-.28*r**3+.12*np.sin(x/90)
crest=72-43*np.exp(-((x-128)/69)**2)-24*np.exp(-((x-290)/36)**2)+9*np.sin(x/31)+5*np.sin(x/16)+2*np.sin(x/8)
depth=y-crest-6*n
z=depth+np.minimum(np.maximum(depth,0)*.37,32)*(np.sin(x/68+y/55)+.21*np.sin(x/14-y/23)) + n*9
t=.39+.24*np.cos(z/14)+.11*np.cos(z/5)+.06*np.sin(z/1.9)+.16*n-.00055*y
gold=np.exp(-((z-40)/1.35)**2)+np.exp(-((z-116)/2.4)**2)+.8*np.exp(-((z-123)/.8)**2)+np.exp(-((z-207)/1.7)**2)
grain=rng.normal(size=x.shape)
a=clip(.6+depth/4)+.48*np.exp(-abs(depth)/12)+1.4*(dust>.89)*np.exp(-abs(depth)/19)
for name,sky,sand in [
    ('day','010f2a 002453 034c88 128ecc 80e7ff','020d35 07266a 0c53ae 1999df 72ddff ffffff'),
    ('dusk','160f32 341939 873749 e47951 ffd591','200e32 582043 a63648 ea6146 ffaa68 fff4d5'),
    ('night','020519 090e29 152147 20416b 317c94','05081a 101337 2d2963 37549c 44a1b2 cdebe7')]:
    bg=ramp(light,sky)+grain[...,None]*2
    bg=mix(bg,bytes_rgb('ffe5ab'),(dust>.996)*rng.random(x.shape)*.68)
    save(name,bg)
    b=ramp(t,sand)
    b=mix(b,ramp(.78+.12*n,sand),np.exp(-abs(depth)/12))
    b=mix(b,bytes_rgb('fffbea'),.75*np.exp(-abs(depth)/3))
    b=mix(b,bytes_rgb('ffca65'),gold+.91*(dust>.989))
    b=b*(1+grain[...,None]*.167)+grain[...,None]*7
    save(name+'_bed',b[:365],a[:365])

for i,(w,h) in enumerate([(108,160),(68,120)]):
    Y,X=np.mgrid[:h,:w]
    p=Y*2*np.pi/h
    q=X-w*.5+6*np.sin(p+i)+3*np.sin(2*p)+1.3*np.cos(5*p)
    fog=0
    for j in range(16):
        line=q+rng.normal()*9+4*np.cos(p*2+j)+2*np.sin(3*p+j)
        fog+=np.exp(-(line/rng.uniform(.6,5))**2)*(.05+.04*np.sin(p+j*4))
    grit=rng.random(q.shape)
    v=fog*.85+np.exp(-(q/16)**2)*(grit>.90)*rng.random(q.shape)
    rgb=ramp(.85*(grit>.98)+.1*rng.random(q.shape),'fffefa ffc04a')
    save('veil'+str(i),np.tile(rgb,(450//h+2,1,1)),np.tile(v,(450//h+2,1)))

# Loose grains lead and trail a dense sheet inside the digit stencil.
Y,X=np.mgrid[:336,:360]
warp=11*np.sin(X/30)+6*np.sin(X/11)+3*np.sin(X/4)
edge=np.minimum(Y-31+warp,304-Y+np.roll(warp,83,axis=1))
scatter=rng.random(Y.shape)
density=clip(.5+edge/55)
coverage=clip((density-scatter)*7+.5)*clip(np.minimum(Y,335-Y)/6)
glint=.23+.16*np.sin(X/15+Y/34)+.12*np.sin(X/5)+.32*rng.normal(size=Y.shape)
gold=clip(glint+.65*np.exp(-abs(edge)/14))
save('auric',ramp(gold,'ffffff fff9dc ffdb7c eaa241'),coverage)
