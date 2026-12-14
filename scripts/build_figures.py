from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import shutil
import argparse
parser=argparse.ArgumentParser(description='Build documentation figures from privacy-safe existing instruction crops')
parser.add_argument('--captures', type=Path, required=True)
args=parser.parse_args()
r=Path(__file__).resolve().parents[1]; out=r/'docs/assets'; out.mkdir(parents=True,exist_ok=True)
src=args.captures
for i,name in enumerate(['album','confirm','save'],1): shutil.copyfile(src/f'{i}-instruction.png',out/f'actual-{name}.png')
font='C:/Windows/Fonts/malgun.ttf'; bold='C:/Windows/Fonts/malgunbd.ttf'
navy='#17334D'; muted='#52677A'; teal='#087E73'; bg='#F3F7FA'; line='#A9BBC9'
def f(n,b=False):return ImageFont.truetype(bold if b else font,n)
def txt(d,xy,s,n=27,color=navy,b=False):d.text(xy,s,font=f(n,b),fill=color)
def centered(d,box,s,n=26,color=navy,b=False):
    x1,y1,x2,y2=box
    for i,t in enumerate(s.split('\n')):
        width=d.textlength(t,font=f(n,b)); d.text(((x1+x2-width)/2,y1+12+i*(n+15)),t,font=f(n,b),fill=color)
def card(d,box,title,body,color=teal):
    d.rounded_rectangle(box,22,fill='white',outline=line,width=2)
    x1,y1,x2,y2=box
    d.rounded_rectangle((x1,y1,x2,y1+12),6,fill=color)
    centered(d,(x1,y1+24,x2,y1+82),title,29,b=True)
    centered(d,(x1+8,y1+94,x2-8,y2),body,24,color=muted)
def arrow(d,pts,color=teal,width=5):
    d.line(pts,fill=color,width=width,joint='curve')
    x,y=pts[-1]; x0,y0=pts[-2]
    if abs(x-x0)>abs(y-y0):
        sign=1 if x>x0 else -1; tri=[(x,y),(x-sign*14,y-9),(x-sign*14,y+9)]
    else:
        sign=1 if y>y0 else -1; tri=[(x,y),(x-9,y-sign*14),(x+9,y-sign*14)]
    d.polygon(tri,fill=color)
# Figure 1: drawn architecture, no captured pixels or invented performance.
im=Image.new('RGB',(1600,970),bg); d=ImageDraw.Draw(im)
txt(d,(60,38),'01  시스템 파이프라인',42,b=True)
txt(d,(60,105),'실제 화면 → OCR·단계 판단 → 근거 검증 → 같은 iPhone의 PiP',28,muted)
card(d,(60,195,370,430),'iPhone 16 · 입력','ReplayKit 방송 확장\nJPEG · 최대 1024px\n최대 1 frame/s')
card(d,(470,195,780,430),'PC · OCR','RapidOCR · 한국어\n문구 + 점수 + 위치\n낮은 점수 후보 제외')
card(d,(880,195,1190,430),'PC · 단계 판단','현재 화면 + 이전 관찰\n규칙 우선 처리\n현재 행동 하나 선택')
card(d,(1290,195,1550,430),'PC · 검증','화면 근거 확인\n순서·최신성·만료\n불명확하면 대기')
arrow(d,[(370,310),(470,310)]); arrow(d,[(780,310),(880,310)]); arrow(d,[(1190,310),(1290,310)])
txt(d,(383,250),'HTTPS',20,teal); txt(d,(380,338),'토큰 인증',18,muted)
card(d,(880,585,1190,805),'선택적 VLM 보조','Ollama · Qwen3.5:2b\n이미지 + OCR + 목표\n제한된 JSON 응답',color='#A36A2C')
arrow(d,[(1035,430),(1035,585)],color='#A36A2C')
txt(d,(785,477),'규칙 판단이',20,muted);txt(d,(785,508),'어려운 경우',20,muted)
arrow(d,[(1190,690),(1240,690),(1240,465),(1420,465),(1420,430)],color='#A36A2C')
card(d,(60,585,610,805),'같은 iPhone · PiP 출력','실제 화면 + 대상 확대 + 한국어 문구\n사용자가 사진 선택·버튼 조작\n자동 터치 없음')
arrow(d,[(1550,430),(1570,430),(1570,855),(660,855),(660,695),(610,695)])
arrow(d,[(210,585),(210,430)])
txt(d,(285,485),'직접 조작 후 새 화면을 다시 수신',23,teal)
txt(d,(60,900),'설명용 도식  |  전송률은 설정값  |  별도 학습·파인튜닝 없음  |  초기 Bluetooth 경로는 제외',23,muted)
im.save(out/'system-pipeline.png')
# Figure 2: actual original crops pasted at native pixels, text never recreated.
im=Image.new('RGB',(1500,620),bg);d=ImageDraw.Draw(im)
txt(d,(50,32),'02  시간 순서로 보는 실제 작은 창 안내',38,b=True)
txt(d,(50,92),'사용자 제공 실기 캡처의 안내 문구만 발췌 · 개인 사진·이름·앨범은 미포함',24,muted)
items=[('01  앨범 메뉴','actual-album.png','앨범에서 사진/동영상 선택','메뉴를 누르면 사진 목록으로 이동'),('02  선택 사진 확인','actual-confirm.png','원하는 사진인지 확인','맞으면 오른쪽 위 확인 선택'),('03  프로필 저장','actual-save.png','새 사진이 편집 화면에 반영','오른쪽 위 완료로 최종 저장')]
for i,(title,name,context,action) in enumerate(items):
    x=50+i*485
    d.rounded_rectangle((x,165,x+440,550),20,fill='white',outline=line,width=2)
    txt(d,(x+24,187),title,28,b=True)
    txt(d,(x+24,240),context,23,muted)
    d.rounded_rectangle((x+20,300,x+420,465),12,fill='#141414')
    crop=Image.open(out/name).convert('RGB'); im.paste(crop,(x+40,320))
    txt(d,(x+24,490),action,22,teal)
    if i<2:arrow(d,[(x+446,365),(x+478,365)])
txt(d,(50,577),'전체 화면을 재구성한 그림이 아님 · 사진 목록 단계는 개인정보 보호를 위해 캡처하지 않음',22,muted)
im.save(out/'actual-guidance-sequence.png')
# Figure 3: native rendering implementation.
im=Image.new('RGB',(1600,450),bg);d=ImageDraw.Draw(im)
txt(d,(55,32),'03  작은 창 영상이 만들어지는 과정',38,b=True)
for i,(title,body) in enumerate([('서버 응답','화면 + 확대 위치\n한국어 caption'),('프레임 구성','640 × 480 합성\nIOSurface · CVPixelBuffer'),('영상 레이어','CMSampleBuffer\nAVSampleBufferDisplayLayer'),('PiP 표시','AVKit 작은 창\n다른 앱 사용 중 유지')]):
    x=55+i*390
    card(d,(x,135,x+330,350),title,body)
    if i<3:arrow(d,[(x+333,245),(x+385,245)])
txt(d,(55,395),'설명용 도식 · 안내는 PiP 내부에 표시 · 카카오톡 버튼 위 임의 오버레이나 자동 클릭은 아님',24,muted)
im.save(out/'pip-rendering.png')
print('Generated 3 figures and copied 3 unchanged actual crops')
