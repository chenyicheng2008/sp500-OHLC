import re
from pathlib import Path
from PIL import Image
B = Path(__file__).parent; D = B/'deckart/project/slides'
M = {  # old blob -> (new blob, image file)
 'de8d384f719a622c22b6628a335125d6': ('462945032d1724a83bcb2ea14f35abc5','b40_sp'),
 '4ce48b6d6df9332ddd508a4b7401c806': ('0eec4b955e08224ee905755f2a0f551e','ewcw'),
 '16ccc8838f9f3ce084fe152e8d3b210d': ('2904a84043f6ad7da35936ef28db7079','ma_all'),
 'bd297128ba6f5143796fead826ec1454': ('5d92e1f210d9305e35f7616d299bbef1','ma_zoom'),
 '8427fc18399f215d65c766de8424735c': ('2bf1f329b84f0a86b14172ba8388bae2','b40_tech'),
 'd771fbac50e52e21c7c933d4c5ad0f6f': ('fac739c0c6aee5cd3fcb33cadbfd0391','b40_sox'),
 '90604f3028130562c4e916501bcea0c4': ('dbe5962df06161fb58e65fcc70dc83be','b40_aihw'),
 '36fa8a68f51aec974c767f8c0e6bdca6': ('3251db42728764eb835132349b495455','xo_ma'),
 '733aaa8b1d9917aabb8967414aa5e8a4': ('24b9e7d619e06663f6c6e2db9db2568e','xo_ms'),
 '671f1ef8eb523729babe5db84239af36': ('9522a4379175144a87942af220c7a306','xog'),
 '35c1a5c2f1fda2258d86d26866ac1c38': ('6829e613cfc2e1381fb827fe9c265157','top10'),
 'c1e4b2d91bcd7ab588eb9fa7757df6e8': ('9a60f5f8aa6dc08b2a59affcb07e99cc','sec3m'),
 'bf9c3c3d69ddbf4f652dd55412133662': ('6859e47d1aa692feb644dedf98e54ca7','lead'),
 'dfbd05ccb9c3eebac339d9460f650314': ('4d08eb8deaf97cf046988e3aad058352','stack'),
 '3ade59694338e85519ee879614e40b37': ('f9a12102bc5067c29c273520c4d88778','net'),
 'ba37ff527b4c6ef5a073607af603f827': ('9630db155fe9bb5369f20871f6a5d131','long'),
 'ae945b2a417b30b69f0ab16fdab20fe4': ('5c0935585ad5843024063f34cd4289e4','time'),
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
