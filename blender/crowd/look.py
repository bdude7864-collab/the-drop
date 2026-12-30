"""All of the pairs named in one picture: python3 look.py out.jpg AB CD"""
import sys,os,pickle,numpy as np
sys.path.insert(0,"/home/claude/work/crowd"); from crowd import *
import bpy; os.chdir(CLOTH); import prev; from prev import scene,shoot,add; from PIL import Image
out,pairs=sys.argv[1],sys.argv[2:]; s=scene(sun=3.0,sky=0.9); at=[]; x=-1.35
def material(pair):
    m=bpy.data.materials.new(pair); m.use_nodes=True; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    def img(k,cs): t=nt.nodes.new("ShaderNodeTexImage"); t.image=bpy.data.images.load(OUT+"T_Story37_People_%s_%s.png"%(pair,k)); t.image.colorspace_settings.name=cs; return t
    nt.links.new(img("BC","sRGB").outputs[0],b.inputs["Base Color"]); q=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(img("ORM","Non-Color").outputs[0],q.inputs[0]); nt.links.new(q.outputs[1],b.inputs["Roughness"]); return m
for pair in pairs:
    m=material(pair)
    for i,p in enumerate(pickle.load(open(OUT+"people_%s.pkl"%pair,"rb"))):
        M=p["mesh"]; uv=M["UV"].copy(); uv[...,0]=(uv[...,0]+i)/2; add(M["V"]+[x,0,0],M["T"],uv,m); at.append((x,p["headz"])); x+=0.90
add(np.array([[-4,-4,0],[4,-4,0],[4,4,0],[-4,4,0]],float),np.array([[0,1,2],[0,2,3]]),None,prev.material("floor","",(0.25,0.25,0.25))); ims=[]
def shot(eye,c,lens,res): shoot("/tmp/cr.png",np.array(eye,float),np.array(c,float),(0,0,1),lens=lens,res=res,samples=5,sun_dir=(0.5,-0.7,0.9),sun=s); return Image.open("/tmp/cr.png").convert("RGB")
top=[shot((1.2,-7.5,1.5),(0,0,0.95),68,(800,520)),shot((-2.4,7.2,1.6),(0,0,0.95),68,(800,520))]; low=[shot((x+0.42,-0.95,z+0.10),(x,-0.02,z+0.03),58,(400,440)) for x,z in at]
o=Image.new("RGB",(1600,960)); [o.paste(i,(800*k,0)) for k,i in enumerate(top)]; [o.paste(i,(400*k,520)) for k,i in enumerate(low)]; o.save(out,quality=88)
