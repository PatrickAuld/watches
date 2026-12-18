"""Bake static crystal fields and their local, scalable minute inclusions."""
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from scipy.spatial import cKDTree, Voronoi
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image

root = Path(__file__).parent
assets = root / 'assets'
assets.mkdir(exist_ok=True)
rng = np.random.default_rng(867)
counts = [120, 91, 69, 52, 40, 31, 24, 19, 15, 12, 9, 6]
angles = np.deg2rad([-43, 28, 100, 171, -122])
seeds = np.vstack(([277,240] + 109*np.stack((np.cos(angles),np.sin(angles)),axis=1),
                   [[263,42],[110,107],[52,230],[119,368]]))
while len(seeds)<max(counts):
    a = rng.uniform(0,2*np.pi,1500)
    candidates = 225 + 211*np.sqrt(rng.random((1500,1)))*np.stack((np.cos(a),np.sin(a)),axis=1)
    seeds = np.vstack((seeds,candidates[cKDTree(seeds).query(candidates)[0].argmax()]))

palette = np.array([[218,171,112],[140,73,38],[184,111,68],[186,98,49],[194,101,75],
                    [220,131,87],[199,103,37],[154,63,34],[193,97,52]])
colors = list(palette)
for i in range(9,len(seeds)):
    near = np.argsort(np.linalg.norm(seeds[:i]-seeds[i],axis=1))[:4]
    choices = palette+rng.uniform(-14,14,(9,1))
    colors.append(choices[np.linalg.norm(choices[:,None]-np.array(colors)[near],axis=2).min(axis=1).argmax()])
colors = np.array(colors)
orient = rng.uniform(0,np.pi,len(seeds))
orient[:9] = [0.5,1.2,0.95,0.3,0.6,0.45,-0.36,0.08,0.85]
noise = rng.standard_normal((768,768))

def sample(x,y):
    return map_coordinates(noise,[y,x],order=1,mode='grid-wrap')

def metal(x,y,angle,color):
    u,v = x*np.cos(angle)+y*np.sin(angle),y*np.cos(angle)-x*np.sin(angle)
    u += .65*sample(x/9,y/9)
    gloss = np.exp(-((u-120)/87)**2)
    scratches = sample(u*1.55,v/17)*15 + sample(u*.64,v/4)*9
    patina = sample(x/21,y/21)*5 + sample(x/3,y/3)*7 + sample(x,y)*12
    light = gloss*30 + scratches + patina + 16 - y*.084
    return color + light[...,None]*[1,.94,.86]

def save(name,values,**options):
    Image.fromarray(np.clip(values,0,255).astype('uint8')).save(assets/name,**options)

y,x = np.indices((450,450))+.5
r = np.hypot(x-225,y-225)
wx = x + .23*sample(x,y)+.65*sample(x/21,y/21)+1.7*sample(x/78,y/78)
wy = y + .23*sample(y,x)+.65*sample(y/21,x/21)+1.7*sample(y/78,x/78)
def bake(hour,points):
    dist,ids = cKDTree(points).query(np.stack((wx,wy),axis=-1),2)
    i,j = ids.transpose(2,0,1)
    d = (dist[:,:,1]**2-dist[:,:,0]**2)/(2*np.linalg.norm(points[i]-points[j],axis=2))
    d = np.minimum(d,224-r)
    field = metal(x,y,orient[i],colors[i])
    seam = np.exp(-(d/.76)**2)
    heat = np.exp(-((d-1.4)/1.05)**2)*.44+np.exp(-abs(d)/4)*.22
    field += heat[...,None]*[96,60,24]
    field += np.gradient(d,axis=0)[...,None]*heat[...,None]*42
    field = field*(1-.88*seam[...,None])+seam[...,None]*[23,5,2]
    save(f'copper_{hour}.webp',field*np.clip(224.5-r,0,1)[...,None],quality=92)
    edges = np.exp(-(d/1.12)**2)*np.clip(224.5-r,0,1)
    save(f'ember_{hour}.png',np.round(gaussian_filter(edges,.72)[::2,::2,None]*15)*[14,7,3])
    vertices = Voronoi(points).vertices
    valid = vertices[np.linalg.norm(vertices-225,axis=1)<141]
    center = valid[np.argmin(np.linalg.norm(valid-[277,240],axis=1))]
    radius = np.linalg.norm(points-center,axis=1)
    normals = (points-center)[radius<radius.min()+.01]/radius.min()
    area = np.bincount(i[r<224]).min()
    size = min(39, .30*radius.min(), np.sqrt(area/5.3))
    Y,X = np.indices((112,112))+.5-56
    dot = np.max(normals[:,0,None,None]*X+normals[:,1,None,None]*Y,axis=0)
    depth = size - np.maximum(dot,.78*np.hypot(X,Y)) + .24*sample(X/5,Y/5)
    gold = metal(X+70,Y+86,.66,[232,187,113])
    gold += np.exp(-((depth-1.7)/1.2)**2)[...,None]*52
    gold *= (1-.86*np.exp(-(depth/.86)**2))[...,None]
    save(f'gold_{hour}.webp',np.dstack((gold,np.clip(depth+1,0,1)*255)),quality=96)
    return np.rint(center).astype(int)

def add(parent,tag,**attrs):
    return ET.SubElement(parent,tag,{k:str(v) for k,v in attrs.items()})

face = ET.Element('WatchFace',width='450',height='450',clipShape='CIRCLE')
add(face,'Metadata',key='CLOCK_TYPE',value='ANALOG')
add(face,'Metadata',key='PREVIEW_TIME',value='10:09:00')
scene = add(face,'Scene',backgroundColor='#000000')
condition = add(scene,'Condition')
expressions = add(condition,'Expressions')
for h,n in enumerate(counts):
    points = seeds[:n] if h!=11 else seeds[[0,1,2,3,5,6]]
    cx,cy = bake(h,points)
    add(expressions,'Expression',name=f'h{h}').text=f'[HOUR_0_11] == {h}'
    branch = add(condition,'Compare',expression=f'h{h}')
    for resource,alpha,ambient in [('copper',255,0),('ember',0,255)]:
        part = add(branch,'PartImage',x=0,y=0,width=450,height=450,alpha=alpha)
        add(part,'Variant',mode='AMBIENT',target='alpha',value=ambient)
        add(part,'Image',resource=f'{resource}_{h}')
    grain = add(branch,'Group',name=f'holdout_{h}',x=cx-56,y=cy-56,width=112,height=112,pivotX='0.5',pivotY='0.5')
    add(grain,'Variant',mode='AMBIENT',target='alpha',value=108)
    for axis in ['scaleX','scaleY']:
        add(grain,'Transform',target=axis,value='[MINUTE] == 0 ? 0 : 1 - [MINUTE] * 0.015')
    tile = add(grain,'PartImage',x=0,y=0,width=112,height=112)
    add(tile,'Image',resource=f'gold_{h}')
ET.indent(face)
ET.ElementTree(face).write(root/'watchface.xml',encoding='utf-8',xml_declaration=True)
