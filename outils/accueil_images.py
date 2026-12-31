import numpy as np,os,sys
from PIL import Image,ImageDraw,ImageEnhance
import os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','')
O='/tmp/accueil-images/';os.makedirs(O,exist_ok=True)  # puis convertir en webp dans assets/accueil/tel/
# nom:(source, x0,y0,x1 fractions ; hauteur deduite 16:10), force
C=dict(
 brooks=('captures/brooks-boatworks-coffre-code-6823',.0,.03,.86),
 cascara=('captures/la-cascara-coffre-code-6969',.1,.0,1),
 noflush=('captures/box-no-flusher-code-8554013',.0,.02,.9),
 mur3=('captures/brooks-boatworks-carte-murale-3-codes',.1,.1,.95),
 thrax=('captures/thrax-andrew-node-enregistrer-70000',.26,.2,.775),
 thraxrue=('captures/thrax-andrew-node-rue-vice-city',.2,.3,.85),
 kit=('captures/thrax-kit-tout-terrain-elite-998',.0,.25,.74),
 tyrone=('captures/tyrone-vendre-butin-20630',.12,.05,.88),
 superette=('captures/superette*braquage-interieur',.05,.0,.85),
 caisse=('captures/superette-gta-6-caisse-butin',.05,.05,.95),
 devanture=('captures/superette-gta-6-devanture-nuit',.1,.1,.9),
 buckme=('captures/argent-gta-6-appli-buckme-comptes',.3,.0,1),
 police=('captures/poursuite-police-autoroute-vice-city',.14,.12,.94),
 plonger=('captures/plonger-sous-l-eau-semer-police',.2,.1,.95),
 pont3=('captures/nager-canal-sous-pont-3-etoiles',.15,.0,.95),
 moto=('captures/fuite-moto-centre-ville',.14,.05,.9),
 cle=('captures/vol-supercar-cloner-cle',.0,.05,.9),
 paynspray=('captures/pay-n-spray-port-gellhorn-vendre-6950',.24,.1,.94),
 caracara=('captures/caracara-trafiquant-revente-5660',.05,.0,.95),
 scooter=('captures/scooter-bros-vehicule-livre-thrax',.05,.0,.95),
 autoroute=('captures/autoroute-vice-city-voiture-rouge',.14,.05,.94),
 bateau=('captures/bateau-en-mer-keys',.12,.05,.92),
 bagarre=('captures/bagarre-passant',.1,.05,.9),
 chute=('captures/chute-moto-carrefour',.14,.05,.94),
 peche=('captures/peche*prise-poisson-perroquet',.0,.0,1),
 epave=('captures/plongee*epave-keys',.14,.02,.9),
 coffreeau=('captures/plongee*extraire-coffre',.1,.02,.9),
 trash=('captures/jeux-gta6-street-trash-titre',.08,.05,.92),
 tel=('captures/telephone-contacts-jason',.1,.05,.95),
 garage=('captures/garage-starfish-island-thrax',.1,.05,.95),
 banque=('rs_jason_lucia_coffre',.1,0,1), bijou=('rs_jason_lucia_04',.0,.0,1),
 semer=('rs_police_pont',.0,.0,1), meeting=('rs_vicecity_meeting_voitures',.0,.0,1),
 helico=('rs_kalaga_helico_news',.05,.0,1), avion=('rs_keys_aerien',.2,.0,1),
 hydro=('rs_grassrivers_hydroglisseur',.1,0,1), basket=('rs_vicecity_basket',0,0,1),
 gellhorn=('rs_port_gellhorn_01',0,0,.9), duo=('rs_jason_lucia_voiture',0,0,1), tour=('rs_vicecity_tour_helico',0,0,1),
 saber=('captures/deposer-sac-butin',.05,.0,.95), armes=('rs_grassrivers_poursuite',0,0,1),
)
import glob
def fix(m,cap):
    a=np.asarray(m).astype(float)/255
    if cap:
        lo=np.percentile(a,.6);hi=np.percentile(a,99.3)
        a=np.clip((a-lo)/max(hi-lo,.25),0,1)
        md=np.median(a.mean(2)); g=np.clip(np.log(.40)/np.log(max(md,.03)),.6,1.15); a=a**g
    m=Image.fromarray((a*255).astype('uint8'))
    return ImageEnhance.Color(m).enhance(1.28) if cap else m
def run():
    P=[]
    for k,(s,x0,y0,x1) in C.items():
        f=sorted(glob.glob(R+s+'*.jpg')); 
        if not f: print('manque',k);continue
        m=Image.open(f[0]).convert('RGB');w,h=m.size
        cw=(x1-x0)*w;ch=cw*10/16
        if ch>h*(1-y0): ch=h*(1-y0);cw=ch*1.6
        m=m.crop((int(x0*w),int(y0*h),int(x0*w+cw),int(y0*h+ch))).resize((720,450),3)
        if k=='brooks':
            from PIL import ImageFilter
            m=m.filter(ImageFilter.MedianFilter(5)); m=ImageEnhance.Contrast(ImageEnhance.Brightness(m).enhance(1.35)).enhance(1.25); m=ImageEnhance.Color(m).enhance(1.15)
        else: m=fix(m,'captures' in s and k!='plonger');m.save(O+k+'.jpg',quality=80,optimize=True);P.append((k,m))
    c=7;o=Image.new('RGB',(c*284,-(-len(P)//c)*195));d=ImageDraw.Draw(o)
    for i,(k,m) in enumerate(P): o.paste(m.resize((280,175)),(i%c*284,i//c*195));d.text((i%c*284+4,i//c*195+178),k,fill='white')
    o.save('/tmp/accueil-images/planche.jpg',quality=88)
if __name__=='__main__': run()
