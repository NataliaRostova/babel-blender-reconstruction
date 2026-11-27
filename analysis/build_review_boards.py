"""Assemble source/frame evidence boards; never alter the reference assets."""
from pathlib import Path
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis'
FONT = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
SMALL = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
cap = cv2.VideoCapture(str(ROOT / 'EXAMPLE.mp4'))

def frame(index):
    cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, bgr = cap.read()
    if not ok:
        raise RuntimeError(f'Cannot decode frame {index}')
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))

camera = Image.new('RGB', (1320, 1278), '#111923')
d = ImageDraw.Draw(camera)
d.text((20, 15), '中段镜头复核｜原视频取帧，非复刻效果', font=FONT, fill='white')
stages = [(282, '框架纵深与滚转'), (348, '汇聚区域移至右侧'),
          (366, '近景贴图掠过'), (390, '侧视阶段，汇聚区域不可稳定辨认'),
          (432, '框架纵深从左侧重新进入'), (456, '重新对轴，片尾碎片进入')]
for i, (n, label) in enumerate(stages):
    x, y = 20+(i%2)*650, 60+(i//2)*400
    camera.paste(frame(n).resize((630, 354)), (x,y))
    d.text((x,y+362), f'f{n:03d} · {n/30:.2f}s  {label}', font=SMALL, fill='#cfdfef')
camera.save(OUT/'camera-study'/'camera-sequence-review.jpg', quality=95)

manual = Image.new('RGB', (1320, 1470), '#111923')
d = ImageDraw.Draw(manual)
d.text((20,15), '人工复核｜左：本地原素材　右：参考视频', font=FONT, fill='white')
rows = [('1-1000048979.jpg', 300, '红色台阶、立柱和上方黑衣人物可辨认；自动匹配未通过'),
        ('4-1000048984.jpg', 396, '室内人物局部可辨认；金发与紫发人物左右次序相反'),
        ('1-1000048988.jpg', 381, '强烈虚焦与运动模糊，暂不确认这一片与左图一一对应')]
for i, (name, n, note) in enumerate(rows):
    x, y = 20, 60+i*460
    manual.paste(Image.open(ROOT/name).resize((630,354)),(x,y))
    manual.paste(frame(n).resize((630,354)),(670,y))
    d.text((x,y+362), name, font=SMALL, fill='#cfdfef')
    d.text((670,y+362), f'f{n:03d} · {n/30:.2f}s', font=SMALL, fill='#cfdfef')
    d.text((x,y+394), note, font=SMALL, fill='#eed8aa')
manual.save(OUT/'asset-matching'/'manual-review.jpg', quality=95)
cap.release()
print('Evidence boards written.')
