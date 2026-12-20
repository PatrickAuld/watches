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
    shade=clip((175-abs(x-225))/75)
    save(name,bg*(1-.60*shade[...,None]**2*(3-2*shade[...,None])))
    b=ramp(t,sand)
    b=mix(b,ramp(.78+.12*n,sand),np.exp(-abs(depth)/12))
    b=mix(b,bytes_rgb('fffbea'),.75*np.exp(-abs(depth)/3))
    b=mix(b,bytes_rgb('ffca65'),gold+.91*(dust>.989))
    b=b*(1+grain[...,None]*.167)+grain[...,None]*7
    save(name+'_bed',b[:365],clip(a[:365])*clip(y[:365]/13)**2*(3-2*clip(y[:365]/13)))

# One continuous fall. Split a few larger grains out before compositing the stencil.
Y,X=np.mgrid[:240,:320]
phase=2*np.pi*Y/240
u=X+6*np.sin(phase+X/33)+2.5*np.cos(2*phase-X/25)+1.3*np.sin(4*phase+X/12)
ribbons=.5+.23*np.sin(u/7)+.15*np.cos(u/3)+.12*np.cos(u/18+phase)
spread=clip((np.minimum(u,319-u)-3)/46)*clip(np.minimum(X,319-X)/18)
scatter=rng.random(Y.shape)
grit=clip((scatter-.67+.22*ribbons)*3.5)
opacity=spread**1.35*(.145+.085*ribbons+.215*grit)
tone=clip(.27+.25*np.cos(u/17+phase)+.39*rng.normal(size=Y.shape))
rgb=ramp(tone,'fbffff fff4d6 ffc663 f09939')
near=np.zeros_like(opacity)
for cx,cy in zip(rng.integers(40,280,84),rng.integers(240,size=84)):
    dy=(Y-cy+120)%240-120
    d=(X-cx)**2+dy**2
    near=np.maximum(near,np.exp(-d/rng.uniform(1.0,2.2)))
near*=spread
def repeat(a):
    return np.concatenate([a,a,a])[:690]
save('auric',repeat(rgb),repeat(opacity*(1-near)))
save('spark',repeat(ramp(clip(.55+.42*np.sin(X/9)),'fffef3 ffce77')),repeat(near))

# Trace the active bed's own crest and gold strata on black.
rim=np.exp(-(depth/1.55)**2)+.21*np.exp(-abs(depth)/7)
drift=(dust>.958)*np.exp(-abs(depth)/13)
silk=np.exp(-((z-19)/1.3)**2)+.5*np.exp(-((z-78)/1.6)**2)
blue=(rim+.7*drift)[...,None]*bytes_rgb('60bedd')+silk[...,None]*bytes_rgb('214673')
amber=(gold+.55*(dust>.986)*np.exp(-abs(z-40)/23))[...,None]*bytes_rgb('ffbe64')
seams=(blue+amber)*clip(.82+.16*grain)[...,None]*clip(y/10)[...,None]
luma=np.maximum(seams[:350].max(axis=2),255*clip(.5+depth[:350]/14)*clip(y[:350]/10))
ink=seams[:350]*255/np.maximum(luma[...,None],1)
Image.fromarray(np.dstack([ink,luma]).clip(0,255).astype('uint8')).save('assets/seams.webp',lossless=True)

# Each rivulet has a periodic spine, a fork that rejoins, and loose edge grains.
Y,X=np.mgrid[:240,:112]
p=2*np.pi*Y/240
for i in range(5):
    a,b,c,d=rng.uniform(0,2*np.pi,4)
    spine=55+15*np.sin(p+a)+7*np.sin(2*p+b)+3*np.sin(4*p+c)
    fork=(-1)**i*19*clip(np.cos(p+d)+.14)**2
    width=2.6+1.5*np.cos(2*p+c)
    flow=.16+.84*clip(.55+.58*np.sin(p+c)+.31*np.sin(3*p+d))
    density=np.zeros_like(spine)
    for line,weight in [(spine,1),(spine+fork,.62)]:
        delta=X-line
        density+=weight*(.67*np.exp(-(delta/width)**2)+.45*np.exp(-(delta/10)**2))
    density*=flow*clip(np.minimum(X,111-X)/8)
    grit=rng.random(X.shape)
    alpha=clip(.34*density+(.48+.52*rng.random(X.shape))*(grit<.53*density))
    hue=clip(.3+.26*np.sin(p+b)+.38*rng.normal(size=X.shape))
    save('rill'+str(i),repeat(ramp(hue,'f4fcff fff9df ffcb64')),repeat(alpha))
