import re
from pathlib import Path
from PIL import Image
B = Path(__file__).parent; D = B/'deckart/project/slides'
M = {  # old blob -> (new blob, image file)
 '1a22b91d180716fb7c2159f3dd2f6a39': ('de8d384f719a622c22b6628a335125d6','b40_sp'),
 '3ba91b51c1fa8204afe9a93c514192c1': ('4ce48b6d6df9332ddd508a4b7401c806','ewcw'),
 '062f38076640b5c8c9dc131be3778da9': ('16ccc8838f9f3ce084fe152e8d3b210d','ma_all'),
 'e59fa514c74c4dc1a266557345e6b2f4': ('bd297128ba6f5143796fead826ec1454','ma_zoom'),
 'a0b3c8c801f4b44fcfe9e40ba854f772': ('8427fc18399f215d65c766de8424735c','b40_tech'),
 'b464953b505455e94b11c15e14c8a3d3': ('d771fbac50e52e21c7c933d4c5ad0f6f','b40_sox'),
 '55ec9dc94fe7ecec271c9fff7a69eb0e': ('90604f3028130562c4e916501bcea0c4','b40_aihw'),
 '259f8db77c0cbd429e42706b7a172b06': ('36fa8a68f51aec974c767f8c0e6bdca6','xo_ma'),
 '4c5ba8fcae37e22e689a5ea4626a4c59': ('733aaa8b1d9917aabb8967414aa5e8a4','xo_ms'),
 'fbdff4d9f77769e4866c296ed5e721fb': ('671f1ef8eb523729babe5db84239af36','xog'),
 '20b0e72cb3c4f7aac1cabfa310efb403': ('35c1a5c2f1fda2258d86d26866ac1c38','top10'),
 'd9bdaca1ccad3cb69cd30a95c83fc3bc': ('c1e4b2d91bcd7ab588eb9fa7757df6e8','sec3m'),
 'e04e3cb7f5f58ae71d385cbc193dda42': ('bf9c3c3d69ddbf4f652dd55412133662','lead'),
 '4d40928e02e76aeccdd6468754320e8a': ('dfbd05ccb9c3eebac339d9460f650314','stack'),
 'f1c82b304fa7d6a8848204323b790c31': ('3ade59694338e85519ee879614e40b37','net'),
 '950b7ad6d261a4f6475b5641ed68c508': ('ba37ff527b4c6ef5a073607af603f827','long'),
 '33326911740c2505d3f24ac7311a3a05': ('ae945b2a417b30b69f0ab16fdab20fe4','time'),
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
