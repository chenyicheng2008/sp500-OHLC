import re
from pathlib import Path
from PIL import Image
B = Path(__file__).parent; D = B/'deckart/project/slides'
M = {  # old blob -> (new blob, image file)
 '462945032d1724a83bcb2ea14f35abc5': ('b857b5ec175a9c746393759f8ecfa0ce','b40_sp'),
 '0eec4b955e08224ee905755f2a0f551e': ('f782aad394d8d8cf29df394e0bd97ada','ewcw'),
 '2904a84043f6ad7da35936ef28db7079': ('702c5fe0c02c40eceff39a2bb54a94a9','ma_all'),
 '5d92e1f210d9305e35f7616d299bbef1': ('12e42529001195ce69227f2f008262b8','ma_zoom'),
 '2bf1f329b84f0a86b14172ba8388bae2': ('a1140174f099f9dfcd32cc4fb0398bec','b40_tech'),
 'fac739c0c6aee5cd3fcb33cadbfd0391': ('53894d91062da663ee105c6fd602dde8','b40_sox'),
 'dbe5962df06161fb58e65fcc70dc83be': ('e7521d0bb75bd9f2d96547bfcedfc27f','b40_aihw'),
 '3251db42728764eb835132349b495455': ('62e62d915aa14026f7d9e6ac11261745','xo_ma'),
 '24b9e7d619e06663f6c6e2db9db2568e': ('16570d10a5eb57862b43e260a8b9a2bf','xo_ms'),
 '9522a4379175144a87942af220c7a306': ('7b628fcbb7e4c9f131d2f2edbb7421d3','xog'),
 '6829e613cfc2e1381fb827fe9c265157': ('f509f24c7eac7e1e1bb7166c31ddead2','top10'),
 '9a60f5f8aa6dc08b2a59affcb07e99cc': ('0f82b2b0fffca42e58b2ed988e0f998c','sec3m'),
 '6859e47d1aa692feb644dedf98e54ca7': ('7c0457c8a242d33d380b7a20ac81c9f9','lead'),
 '4d08eb8deaf97cf046988e3aad058352': ('15cd437d22ec705769cea511393c7c62','stack'),
 'f9a12102bc5067c29c273520c4d88778': ('d2e7fcb3e6225d020b54f4e5d2ff3eab','net'),
 '9630db155fe9bb5369f20871f6a5d131': ('4cb6831897931ec054c66e6c29ffcade','long'),
 '5c0935585ad5843024063f34cd4289e4': ('160ca318db137bc7093424bb541cb0fb','time'),
}
n = 0
for f in D.glob('*.html'):
    t = f.read_text(encoding='utf-8'); o = t
    def rep(m):
        global n
        old = m.group(1); new, img = M[old]; n += 1
        w0, h0 = Image.open(B/f'img/{img}.png').size; a = w0 / h0
        tag = m.group(0).replace(old, new)
        mw, mh = re.search(r'width:(\d+(?:\.\d+)?)px', tag), re.search(r'height:(\d+(?:\.\d+)?)px', tag)
        W, H = float(mw.group(1)), float(mh.group(1))
        w = min(W, H * a); h = w / a
        tag = re.sub(r'width:\d+(?:\.\d+)?px', f'width:{w:.0f}px', tag, count=1)
        tag = re.sub(r'height:\d+(?:\.\d+)?px', f'height:{h:.0f}px', tag, count=1)
        print(f.stem, img, f'{W:.0f}x{H:.0f} -> {w:.0f}x{h:.0f}')
        return tag
    t = re.sub(r'<img src="/_blob/([0-9a-f]{32})"[^>]*>', rep, t)
    if t != o: f.write_text(t, encoding='utf-8')
print('swapped', n)
