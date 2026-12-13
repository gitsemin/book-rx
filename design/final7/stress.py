import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import *
cover, photo = load_assets()
base = dict(CONTENT, cover=cover, photo=photo)
cases = {
 's': dict(quote='완벽한 준비는 없어요. 지금 시작하세요.', keyword='지금 시작'),
 'l': dict(quote='해야 할 일은 영원히 줄지 않으니, 가장 아끼는 것부터 오늘 먼저 하고 나머지는 남겨 두어도 된다고 이 책은 오래 말해 왔어요.', keyword='오늘 먼저'),
 'n': dict(quote='좋아하는 일은 다 끝낸 다음이 아니라, 지금 해도 된다고 이 책은 말해요.', keyword=None),
}
for d in ('d13', 'd21b'):
    for k, v in cases.items():
        c = dict(base, **v)
        ALL[d](c).save(f'st_{d}_{k}.png')
