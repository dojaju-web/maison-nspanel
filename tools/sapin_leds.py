import numpy as np, cv2, json
OFF='/mnt/user-data/uploads/90e85251-image.jpg'; ON='/mnt/user-data/uploads/180a6691-image.jpg'
off=cv2.imread(OFF).astype(np.float32); on=cv2.imread(ON).astype(np.float32)
H,W=off.shape[:2]
D=np.clip(on-off,0,255)                       # lumière ajoutée par la guirlande (BGR)
lum=D.max(2)
sm=cv2.GaussianBlur(lum,(0,0),1.2)
# maxima locaux
mx=cv2.dilate(sm,np.ones((9,9),np.uint8))
peaks=np.argwhere((sm==mx)&(sm>70))
leds=[]
for y,x in peaks:
    y0,y1,x0,x1=max(0,y-2),min(H,y+3),max(0,x-2),min(W,x+3)
    c=D[y0:y1,x0:x1].reshape(-1,3).mean(0)[::-1]       # RGB
    m=c.max(); 
    if m<=0: continue
    col=c/m*255
    # saturation : on renforce la teinte pour que le point reste coloré
    hsv=cv2.cvtColor(np.uint8([[col]]),cv2.COLOR_RGB2HSV)[0,0].astype(int)
    hsv[1]=min(255,int(hsv[1]*1.35+25)); hsv[2]=255
    rgb=cv2.cvtColor(np.uint8([[hsv]]),cv2.COLOR_HSV2RGB)[0,0]
    leds.append((float(sm[y,x]),int(x),int(y),[int(v) for v in rgb]))
leds.sort(reverse=True)
print('LED détectées',len(leds),'  min/max intensité',leds[-1][0],leds[0][0])
json.dump(leds,open('leds_raw.json','w'))

# --- images ---
Dl=cv2.GaussianBlur(D,(0,0),3)*1.3
Damb=np.minimum(D,Dl)
amb=np.clip(off+Damb,0,255).astype(np.uint8)
import os
out='/home/claude/maison-nspanel/custom_components/maison_nspanel/meteo/sapin'
os.makedirs(out,exist_ok=True)
# fond (≈ #151516) retiré : l'image est ensuite superposée en mode « screen » sur n'importe quel fond sombre, sans cadre visible
BG=np.array([22,22,24],np.float32)
sub=lambda im: np.clip(im.astype(np.float32)-BG,0,255).astype(np.uint8)
cv2.imwrite(out+'/sapin_off_2.webp',sub(off),[cv2.IMWRITE_WEBP_QUALITY,92])
cv2.imwrite(out+'/sapin_on_2.webp',sub(amb),[cv2.IMWRITE_WEBP_QUALITY,92])
keep=leds[:130]
compact=[[round(x/W*100,2),round(y/H*100,2),'%02x%02x%02x'%tuple(c),round(min(1,s/200),2)] for s,x,y,c in keep]
json.dump(compact,open('leds.json','w'),separators=(',',':'))
print(len(compact),os.path.getsize(out+'/sapin_off_2.webp'),os.path.getsize(out+'/sapin_on_2.webp'))
