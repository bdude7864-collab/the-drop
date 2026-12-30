"""The man on the rope in 3.2 for dress.py: the night shift of Carrick Ground Engineering. A high-visibility jacket that was yellow once, navy where one leans on things, silver bands with cracks,
the firm's sign on the back; navy work trousers with a band under the knee; black boots. All of it has the grey slurry of the drill on it. Millimetres."""
import numpy as np
import eli, carrick
from dress import P, box, lay, arc, noise, sstep, cloud
GLO=np.float32([0.2850,0.3150,0.0320]); NAVY=np.float32([0.0170,0.0205,0.0310]); SLURRY=np.float32([0.205,0.200,0.185]); BLACK=np.float32([0.0130,0.0132,0.0140])
def slurry(c,where):
    """Splashes and wiped smears of what comes up with the drill, dried grey. where: 0 to 1."""
    sp=sstep(2.05-1.35*where,2.75-1.25*where,0.75*c.fine+0.55*c.mid)*np.clip(where*1.8,0,1); wipe=np.clip(sstep(0.35,1.7,0.55*c.big+0.65*c.mid+1.3*where-0.75),0,1)*np.clip(where*1.5,0,1)
    c.mix(wipe*0.46,SLURRY*0.86,0.93); c.mix(sp*0.80,SLURRY*(0.95+0.08*c.fine)[...,None],0.95); c.H+=0.35*sp
class Jacket(eli.Jacket):
    name="Rigger_Jacket"; trim=NAVY; tris=36000
    def panel(s,reg,al,ro): return np.where(reg<0.5,np.where(np.abs(ro)<90,0,2),np.where(reg<1.5,3,5)+np.where(np.abs(ro)<90,0,1)).astype(int)      # each sleeve from two halves: a tube cannot be laid flat
    def parts(s,f):
        q=super().parts(f); far=99.0; q.navy=np.where(q.arm,(s.L1+34)-f.al,f.z-(s.hem+128)); q.bands=[np.where(q.arm,np.abs(f.al-(s.L1-66)),np.abs(f.z-(s.zs-226))),np.where(q.arm,np.abs(f.al-(s.L1+92)),np.abs(f.z-(s.hem+178)))]; q.band=np.minimum(*q.bands)
        q.brace=np.where(f.t&(f.z>s.zs-226),np.abs(np.abs(f.x)-118),far); q.all=np.minimum(q.band,q.brace); q.label=np.where(f.fr,box(f.x-96,f.z-(s.zs-128),46,20,4),far); q.yoke=np.full_like(f.z,far); return q
    def relief(s,f,mm): q=s.parts(f); return super().relief(f,mm)+lay(f,q.navy,0.6,0.8)+lay(f,q.all-25,0.9,0.7)+lay(f,q.label,0.8,0.8)
    def paint(s,f,c):
        q=s.parts(f); a=arc(f.ro,f.ra); c.base(GLO,0.84); wv=0.5+0.5*np.sin((c.mmx+c.mmy)*2*np.pi/1.4); fade=np.clip(0.42+0.20*c.big+0.12*c.mid,0,1); c.mix(fade*0.40,GLO*np.float32([1.20,1.12,3.2]),0.88); c.col*=(0.94+0.10*wv)[...,None]
        shade=np.clip(0.30+0.22*c.big+0.18*c.mid+0.45*sstep(s.L1-120,s.L1+20,f.al)*q.arm,0,1); c.mix(shade*0.56,np.float32([0.112,0.108,0.058]),0.90)                                          # soot and hands
        c.mix(sstep(0.5,-0.5,q.navy),NAVY*(0.92+0.16*wv+0.08*c.fine)[...,None],0.88); blk=np.maximum.reduce([sstep(0.6,-0.6,q.cuff),sstep(0.6,-0.6,q.tab)]); c.mix(blk,BLACK*(0.8+0.4*c.cord),0.82); c.tape(np.maximum(sstep(25,24.4,q.band),sstep(25,24.4,q.brace)))
        z=q.zip; c.mix(sstep(12.6,12.0,z),BLACK*1.2,0.70); tooth=sstep(3.6,3.0,z)*(0.5+0.5*np.sign(np.sin(f.z*2*np.pi/2.6+np.where(f.x>0,np.pi,0)))); c.mix(np.where(f.fr,tooth,0),np.float32([0.050,0.050,0.053]),0.45)
        for d in(q.pock,): c.mix(sstep(3.4,2.8,d),BLACK*1.2,0.62)
        for l,k in((np.where(f.fr,z-16,99.0),f.z),(q.pock-7,f.z+f.x),(q.navy+3,a+f.x),(q.navy-3,a+f.x),(q.cuff+4,a),(q.tab+3,f.al+a),(q.band-22,f.x+f.y+a),(q.brace-22,f.z),(q.side-5,f.z),(np.where(f.t,f.z-s.hem-18,99.0),a),(np.where(q.arm,f.al-76,99.0),a)): c.row(l,k,1.0,pitch=2.8,length=2.0,w=0.36)
        c.seams([q.navy,q.cuff,q.tab,q.band-25,q.brace-25,z-12.5,q.pock-3]); carrick.printed(c,carrick.sign(190,104,5,25),-f.x,f.z-(s.zs-122),f.bk,(190,104),much=0.86); carrick.printed(c,carrick.sign(84,26,9,8.4,stacked=False),f.x-96,f.z-(s.zs-128),f.fr,(84,26),much=0.90)
        slurry(c,np.clip(np.where(q.arm,0.34+0.55*sstep(s.L1-60,s.L-30,f.al),0.30+0.50*sstep(s.zs-260,s.hem,f.z))+0.12*f.fr,0,1)); c.wear(low=np.where(f.t,f.z-s.hem+150,np.where(q.arm,s.L-f.al+90,430.0)),mud=0.30)
class Trousers(eli.Workpants):
    name="Rigger_Trousers"; trim=NAVY; tris=34000
    def paint(s,f,c):
        old=eli.CANVAS; eli.CANVAS=NAVY*1.25
        try: super().paint(f,c)
        finally: eli.CANVAS=old
        band=np.abs(f.z-(s.zk-136)); c.tape(sstep(25,24.4,band)); c.row(band-22,arc(f.ro,f.ra),1.0,pitch=2.8,length=2.0,w=0.36); c.seams([band-25]); slurry(c,np.clip(0.18+0.72*sstep(s.zk+120,s.lz,f.z),0,1))
class Boots_(eli.Workboots):
    name="Rigger_Boots"; trim=BLACK
    def paint(s,f,c):
        super().paint(f,c); at=np.stack([f.x,f.y,f.z],-1).astype(np.float32); big,mid=cloud(at,58,31),cloud(at,17,32); c.mix(np.full(f.z.shape,0.80,np.float32),np.float32([0.0170,0.0168,0.0172])*(1+0.08*mid+0.06*c.fine)[...,None],0.60); film=np.clip(0.34+0.10*mid+0.10*big,0,0.7)*sstep(190,60,f.z); c.mix(film*0.7,SLURRY*0.6,0.92); m=np.clip(sstep(-0.2,2.0,0.45*mid+0.35*big+0.45*c.fine+1.9*sstep(66,2,f.z)-0.5),0,1); c.mix(m*0.75,SLURRY*(0.95+0.06*mid)[...,None],0.95); c.H+=0.5*m
SPEC=dict(jacket=Jacket,workpants=Trousers,boots=Boots_)
