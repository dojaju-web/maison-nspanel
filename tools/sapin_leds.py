"""Génère les images du sapin (PNG RGBA détourés, éteint / allumé) et la liste des LED.
Usage : python3 sapin_leds.py éteint.png allumé.png   (même cadrage, fond transparent)"""
import numpy as np, cv2, json, os, sys
OFF, ON = sys.argv[1], sys.argv[2]
rd = lambda f: cv2.imread(f, cv2.IMREAD_UNCHANGED)
offi, oni = rd(OFF), rd(ON)
A = np.maximum(offi[..., 3], oni[..., 3]).astype(np.float32) / 255      # alpha commun
pre = lambda im: im[..., :3].astype(np.float32) * (im[..., 3:4].astype(np.float32) / 255)
off, on = pre(offi), pre(oni)                                           # prémultipliés (sur noir)
H, W = off.shape[:2]
D = np.clip(on - off, 0, 255)                                           # lumière ajoutée (BGR)
sm = cv2.GaussianBlur(D.max(2), (0, 0), 1.2)
mx = cv2.dilate(sm, np.ones((9, 9), np.uint8))
leds = []
for y, x in np.argwhere((sm == mx) & (sm > 70)):
    c = D[max(0, y-2):y+3, max(0, x-2):x+3].reshape(-1, 3).mean(0)[::-1]
    if c.max() <= 0: continue
    hsv = cv2.cvtColor(np.uint8([[c / c.max() * 255]]), cv2.COLOR_RGB2HSV)[0, 0].astype(int)
    hsv[1] = min(255, int(hsv[1] * 1.35 + 25)); hsv[2] = 255
    leds.append((float(sm[y, x]), int(x), int(y), [int(v) for v in cv2.cvtColor(np.uint8([[hsv]]), cv2.COLOR_HSV2RGB)[0, 0]]))
leds.sort(reverse=True)
print('LED détectées', len(leds))
amb = np.clip(off + np.minimum(D, cv2.GaussianBlur(D, (0, 0), 3) * 1.3), 0, 255)
def save(pm, name):
    a = np.maximum(A, 1e-3)[..., None]
    rgb = np.clip(pm / a, 0, 255)
    cv2.imwrite(name, np.dstack([rgb, A * 255]).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'custom_components', 'maison_nspanel', 'meteo', 'sapin')
save(off, out + '/sapin_off_3.webp'); save(amb, out + '/sapin_on_3.webp')
compact = [[round(x/W*100, 2), round(y/H*100, 2), '%02x%02x%02x' % tuple(c), round(min(1, s/200), 2)] for s, x, y, c in leds[:130]]
json.dump(compact, open('leds.json', 'w'), separators=(',', ':'))
print(len(compact), [os.path.getsize(out + f'/sapin_{k}_3.webp') for k in ('off', 'on')])
