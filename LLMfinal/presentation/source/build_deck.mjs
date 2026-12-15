import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [template,packages,skill] = process.argv.slice(2);
if (!template || !packages || !skill) throw new Error('Usage: node build_deck.mjs <template.pptx> <runtime-node-modules> <presentation-skill>');
const {FileBlob,PresentationFile} = await import(pathToFileURL(path.join(packages,'@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const {makeSpeakerNotesParagraphs}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const root=path.resolve(import.meta.dirname,'../..');
const out=path.join(root,'presentation');
await fs.mkdir(path.join(out,'build'),{recursive:true});
const p=await PresentationFile.importPptx(await FileBlob.load(template));
const originals=[...p.slides.items];
const F='나눔스퀘어 네오 Bold', H='나눔스퀘어 네오 Heavy', navy='#111D41',blue='#173463', green='#E8F0E4';
const sectionNames=['서론','기존 연구','방법론','실험','결론','향후 계획'];
const numerals=['Ⅰ','Ⅱ','Ⅲ','Ⅳ','Ⅴ','Ⅵ'];
function text(s,t,x,y,w,h,size=22,color='#111111',bold=false,align='left',name='Body'){
 if(t.split('\n').some(line=>/\.$/.test(line.trim())))throw new Error('Trailing period '+t);
 const a=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 a.text=t;a.text.style={typeface:bold?H:F,fontSize:(Math.round(size*1.5)/2)+'pt',color,bold,alignment:align,verticalAlignment:'top',insets:0,autoFit:'none'};return a;
}
function table(s,v,y,h,widths,fs=21){
 const a=s.tables.add({rows:v.length,columns:v[0].length,left:65,top:y,width:1150,height:h,columnWidths:widths,values:v});
 a.borders.assign({style:'solid',fill:'#BAC0C9',width:.7});
 for(let r=0;r<v.length;r++)for(let c=0;c<v[0].length;c++){
  const z=a.getCell(r,c);z.fill=r===0?navy:r%2?'#FFFFFF':'#F3F4F6';
  z.text.style={typeface:F,fontSize:(Math.round(fs*1.5)/2)+'pt',bold:r===0,color:r===0?'#FFFFFF':'#111111',alignment:'center',verticalAlignment:'middle',insets:9,autoFit:'none'};
 }
 return a;
}
async function img(s,file,x,y,w,h,alt){const b=await fs.readFile(path.join(root,file));s.images.add({blob:new Uint8Array(b),contentType:'image/png',alt,fit:'contain',position:{left:x,top:y,width:w,height:h}})}
function note(s,cues,sources=[]){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
async function base(section,title,lead='',source=''){
 const s=p.slides.addCopy(originals[3]);const i=p.slides.items.length-1;
 const records=(await p.inspect({select:`$.slides[${i}].elements[*]`,include:['id','text','position']})).records;
 p.delete(records.filter(r=>r.position&&((r.position.top>=115&&r.position.top<680)||(r.position.top<115&&r.position.left>950&&r.position.height>80))).map(r=>r.id));
 for(const r of records){
  if(!r.text && r.position && r.position.top<0)p.resolve(r.id).position={...r.position,top:0};
  if(r.position?.top<115&&(r.text==='Introduction'||sectionNames.includes(r.text))){let a=p.resolve(r.id);a.text=sectionNames[section];a.text.style={typeface:H,fontSize:'19pt',bold:true,color:navy};}
  if(r.text==='Ⅰ')p.resolve(r.id).text=numerals[section];
  if(r.position?.top>=680 && /^\d+$/.test(r.text||''))p.resolve(r.id).text=String(i-originals.length+1);
  if(r.text==='１')p.resolve(r.id).text=numerals[section];
 }
 text(s,title,65,130,1148,48,30,blue,true,'left','Title');
 if(lead)text(s,lead,73,194,1128,66,22,'#222222',false,'left','Subtitle');
 if(source)text(s,source,65,655,1135,26,12,'#606060',false,'left','Source');
 return s;
}
function lines(s,rows,x=74,y=290,w=1120,gap=76,size=25){rows.forEach((r,i)=>text(s,r,x,y+i*gap,w,gap-9,size));}
function box(s,t,x,y,w,h=88){let a=s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:green,line:{fill:'#91A28B',width:1}});a.text=t;a.text.style={typeface:F,fontSize:22,color:'#111111',alignment:'center',verticalAlignment:'middle',insets:10,autoFit:'none'}}
function arrow(s,x,y,w=33){s.shapes.add({geometry:'rightArrow',position:{left:x,top:y,width:w,height:20},fill:'#91A28B',line:{fill:'none',width:0}})}
let s=p.slides.addCopy(originals[0]);
let r=(await p.inspect({select:`$.slides[${p.slides.items.length-1}].elements[*]`,include:['id','text','position']})).records;
p.delete(r.filter(a=>a.text).map(a=>a.id));
text(s,'LLM VLM 서비스 개발',65,146,340,30,20,'#FFFFFF',true);
text(s,'지금 뭐 눌러?\n화면을 이해하고 다음 행동을 안내하는 iPhone 도우미',65,213,1150,160,39,navy,true,'left','Title');
text(s,'고령자를 위한 화면 기반 단계 안내 서비스 최종 발표',65,404,1130,56,25,'#555555',false,'left','Subtitle');
text(s,'2026년 12월',65,548,500,35,22,navy);
note(s,['작은 버튼을 찾기 어려운 사용자가 다음 행동 하나를 확인하고 직접 누르는 안내 서비스를 소개함','실제 iPhone의 화면 수신과 PiP 안내를 통합했으며 VLM 효과의 한계를 별도로 설명함'],['docs/ARCHITECTURE.md','docs/EVALUATION.md']);
s=await base(0,'목차');
sectionNames.forEach((t,i)=>{text(s,numerals[i],124,237+i*61,65,42,27,blue,true,'center');text(s,t,224,237+i*61,850,42,27,navy,true)});
note(s,['배경에서 출발해 구현과 실험의 근거를 설명한 뒤 한계와 후속 계획을 제시함']);
s=await base(0,'다음 버튼을 찾는 순간부터 도움이 필요한 사용자','설명 문장을 실제 화면의 버튼과 연결하는 부담을 줄이는 것이 목표임');
lines(s,['가족에게 같은 조작 방법을 반복해서 물어보는 상황을 출발점으로 삼음','사용자는 현재 화면의 작은 버튼과 다음 행동을 함께 파악해야 함','사진 선택과 저장은 사용자가 직접 결정하고 실행하도록 설계함'],74,283,1115,92,25);
text(s,'검증할 질문   화면을 공유하면 다음 행동 하나를 쉬운 문구로 안내할 수 있는가',74,589,1115,50,23,blue,true);
note(s,['고령 사용자 불편은 서비스 설계의 출발점이며 이번 작업에서 사용자 집단 연구를 수행한 것은 아님'],['docs/DEMO.md','https://www.cs.ubc.ca/labs/edapt/papers/zachary2018.pdf']);
s=await base(0,'사용자 목표는 카카오톡 프로필 사진 변경임','현재는 한 작업의 단계 안내를 실제 iPhone에서 연결한 프로토타입임');
['사용자 요청\n프로필 사진 변경','현재 단계 확인\n한 행동만 안내','사용자 직접 선택\n사진 확인과 저장'].forEach((t,i)=>{box(s,t,75+i*395,300,350,100);if(i<2)arrow(s,434+i*395,340)});
lines(s,['처음 연결과 설치는 자녀가 돕는 사용 흐름으로 설계함','작은 안내창에서 현재 화면과 목표 확대, 한국어 문구를 함께 제공함'],75,451,1110,74,24);
note(s,['초기 디자인의 가족용 홈 화면은 실제 앱 화면과 구분해야 하므로 이 발표에서는 최종 iPhone 흐름과 실제 안내 문구에 집중함'],['docs/ARCHITECTURE.md']);
s=await base(1,'기존 연구에서 학습 지원과 GUI 해석을 참고함','사용자가 직접 수행하는 단계 안내에 화면 해석 기술을 적용함','출처   Help Kiosk 2018   AppAgent 2023   SeeClick 2024');
table(s,[['연구','접근 방법','본 프로젝트의 참고점'],['Help Kiosk','보조 화면에서 스마트폰 학습 지원','단계 설명과 강조 표시'],['AppAgent','멀티모달 모델로 스마트폰 앱 조작','목표와 화면을 함께 해석'],['SeeClick','스크린샷에서 GUI 대상 위치 추정','문구와 시각적 위치의 연결'] ],285,288,[260,445,445],23);
text(s,'본 프로젝트는 사진 선택과 확인을 사용자에게 맡기는 안내 흐름을 구현함',75,605,1115,40,23,blue,true);
note(s,['기존 연구와 직접 성능 비교를 수행하지 않았으며 표는 접근 방법의 비교임'],['https://www.cs.ubc.ca/labs/edapt/papers/zachary2018.pdf','https://arxiv.org/abs/2312.13771','https://arxiv.org/abs/2401.10935']);
s=await base(2,'같은 iPhone의 화면을 PC에서 분석해 PiP로 안내함','ReplayKit 화면 방송을 받고 OCR과 단계 판단을 거쳐 안내 데이터를 반환함','출처   프로젝트 기술 구조');
await img(s,'docs/assets/system-pipeline.png',65,275,1150,330,'실제 코드 구조에 따른 시스템 설명 도식');
note(s,['사용자가 화면 방송을 시작함','화면은 HTTPS를 통해 Windows PC로 전송되며 완전한 온디바이스 처리는 아님','도식은 처리 순서를 설명하며 실측 지연이나 처리량을 나타내지 않음'],['docs/ARCHITECTURE.md']);
s=await base(2,'앱과 방송 확장을 분리해 빌드하고 기기에 설치함','Windows 분석 서버와 macOS 빌드 환경을 연결해 Swift 앱을 구성함');
table(s,[['구성','사용 도구','적용한 역할'],['iPhone 앱','SwiftUI와 AVKit','현재 화면과 안내 영상을 작은 창으로 표시함'],['화면 방송 확장','ReplayKit','카카오톡을 연 동안 비디오 프레임을 전달함'],['빌드와 설치','GitHub Actions macOS와 AltStore','서명 전 IPA 빌드 후 기기에 재서명해 설치함'],['분석 서버','Python과 HTTPS 중계','토큰 인증 후 화면 분석과 안내 응답을 수행함'] ],280,328,[260,380,510],22);
note(s,['빌드 통과, 서명과 설치, 실제 표시 성공은 별도 근거임','설정 예시에는 실제 주소나 토큰을 포함하지 않음'],['phone-guide/ios-capture/project.yml','docs/SETUP.md','docs/SECURITY.md']);
s=await base(2,'OCR 문구와 관찰한 단계로 다음 행동을 좁힘','같은 완료 버튼도 사진 선택 이력이 있는지 확인한 뒤 안내함');
table(s,[['입력 근거','설정과 판단','처리'],['한국어 문구','RapidOCR 한국어 모바일 인식기','글자와 점수 및 사각형을 추출함'],['후보 필터','인식 점수 0.75 이상','낮은 점수와 중복 후보를 제외함'],['좌표 표현','화면 크기 기준 0~1000','화면 크기와 별개로 비율 위치를 전달함'],['관찰 단계','앨범 진입과 사진 미리보기 이력','확인과 최종 저장을 구분함'] ],280,320,[280,420,450],22);
text(s,'0.75는 후보 필터 설정값이며 측정된 정확도 75%를 의미하지 않음',75,620,1115,30,19,'#B00020',true);
note(s,['인식기는 PPOCRV5 MOBILE이며 검출기는 RapidOCR 기본 다운로드 구성과 구분함','카메라 아이콘은 현재 상대적 문구 안내를 사용하며 VLM 좌표를 직접 적용하지 않음'],['phone-guide/screen_text.py','phone-guide/ios_guidance.py','docs/ARCHITECTURE.md']);
s=await base(2,'VLM은 규칙 판단이 어려운 화면의 보조 후보를 생성함','기존 모델에 이미지와 OCR 및 목표를 제공하고 허용된 JSON 출력을 검사함');
table(s,[['항목','현재 설정','의미'],['모델과 실행','Qwen3.5 2B와 Ollama','PC에서 기존 모델을 로컬 실행함'],['입력','이미지와 OCR 및 이전 단계','보이는 화면과 목표 문맥을 함께 제공함'],['출력','mode와 label 및 choice','행동과 대상 후보를 제한함'],['생성 설정','temperature 0 / context 4096 / 출력 160','추론 입력과 응답 길이를 제한함'],['iPhone 경로 제한','최대 6초','제한 초과와 불확실한 출력은 대기함'] ],280,332,[240,440,470],21);
text(s,'추가 학습과 파인튜닝은 수행하지 않았으며 VLM의 실앱 성능 향상은 미입증임',75,627,1115,28,19,'#B00020',true);
note(s,['6초는 요청 타임아웃이며 평균 응답 시간이나 성능 목표 달성치가 아님','현재 실기 성공의 VLM 기여도와 필수성을 입증하지 못함'],['docs/VLM_RATIONALE.md','phone-guide/model_guidance.py']);
s=await base(2,'사진 선택과 확인 및 저장을 서로 다른 단계로 관리함','이전 안내만으로 사용자 선택이나 저장 성공을 가정하지 않음');
const steps=['프로필\n편집','카메라\n메뉴','앨범','사진\n선택','사진\n확인','완료로\n저장'];
steps.forEach((t,i)=>{box(s,t,65+i*195,295,170,104);if(i<5)arrow(s,238+i*195,335,22)});
lines(s,['사진 목록에서는 원하는 사진을 고르도록 안내하고 기다림','미리보기에서는 선택한 사진을 사용자가 확인하도록 안내함','편집 화면에 돌아오면 완료 버튼을 통한 최종 저장을 안내함'],75,447,1115,60,23);
note(s,['각 단계는 현재 관찰 화면과 이력으로 구분함','카메라 위치는 글자 없는 아이콘을 위한 상대 문구이며 현재 프로덕션의 시각 좌표 예측 경로와 구분함'],['docs/ARCHITECTURE.md','docs/EVALUATION.md']);
s=await base(2,'안내 영상을 만들어 AVKit PiP에 표시함','같은 iPhone에서 카카오톡을 보면서 작은 창의 안내를 확인하도록 구현함','출처   프로젝트 PiP 영상 생성 도식');
await img(s,'docs/assets/pip-rendering.png',65,275,1150,282,'640x480 영상 프레임을 AVKit PiP로 표시하는 설명 도식');
text(s,'입력이 중단되거나 화면 근거가 바뀌면 과거 지시를 지우고 대기함',75,591,1115,40,23,blue,true);
note(s,['640x480 안내 프레임을 IOSurface CVPixelBuffer와 CMSampleBuffer로 변환함','AVSampleBufferDisplayLayer와 AVPictureInPictureController를 사용함','실제 카카오톡 버튼 위 임의 네이티브 오버레이와 구분되는 작은 영상창 방식임','초당 최대 한 장 업로드와 약1초 결과 요청은 설정값이며 실측FPS와 지연이 아님'],['docs/ARCHITECTURE.md','phone-guide/ios-capture/GuidanceFrameFactory.swift']);
s=await base(3,'실제 작은 창에서 앨범과 확인 및 저장 안내를 관찰함','개인정보를 제외한 실제 안내 문구 발췌를 시간 순서로 제시함','출처   사용자가 제공한 실제 iPhone 안내 문구 발췌');
const assets=['actual-album.png','actual-confirm.png','actual-save.png'];
const heads=['앨범 항목 선택','선택한 사진 확인','완료로 최종 저장'];
for(let i=0;i<3;i++){text(s,heads[i],65+i*395,282,360,40,25,blue,true,'center','Panel heading');await img(s,'docs/assets/'+assets[i],65+i*395,345,360,180,heads[i]+' 실제 안내 문구 발췌')}
text(s,'사진 목록은 개인정보 보호를 위해 촬영하지 않았으며 해당 장면의 전체 캡처는 미포함임',75,586,1115,50,21,'#555555');
note(s,['세 이미지의 검정 문구 영역은 원본 실제 캡처의 발췌이며 문구를 새로 합성하지 않음','세 이미지가 처음부터 끝까지의 모든 단계를 촬영한 것은 아님','최종 저장까지 안내가 맞았다는 사용자 확인은 별도의 1회 기능 흐름 관찰 기록임'],['docs/DEMO.md','evaluation/results/device-observations.json']);
s=await base(3,'실기 관찰과 자동 검사는 서로 다른 범위를 확인함','기기 환경과 단일 작업 확인을 기록하고 반복 성공률과 구분함');
table(s,[['구분','확인한 내용','해석 범위'],['현재 확인한 기기','iPhone 16 / iOS 27.2.1','과거 성공 시점의 동일 OS 여부는 미기록임'],['현재 확인한 앱','카카오톡 26.10.3 / Capture 0.12','다른 버전의 일반화는 미검증임'],['사용자 실기 확인','사진 선택과 확인 및 완료 저장 1회','단일 작업 기능 흐름 확인임'],['자동 검사','서버 회귀 146건과 평가 도구 4건','합성 입력과 모의 응답 및 HTTP 검사임'] ],280,326,[240,470,440],21);
note(s,['현재 기기 버전은 iOS27.2.1 24B156이며 과거 성공 실기 시점 버전으로 소급하지 않음','CI 통과는 실제 과제150회 성공이나 VLM정확도를 뜻하지 않음'],['docs/EVALUATION.md','https://github.com/heeyoung1222/LLM_VLM/actions/runs/49263658094']);
s=await base(3,'즐겨찾기 선택 화면의 누락 조건을 보강함','고정 제목과 닫기 표시의 상단 배치 및 앨범 진입 이력이 맞을 때만 선택 대기로 처리함');
table(s,[['관찰한 문제','수정한 근거','수정 후 확인'],['사진 선택 제목 대신 즐겨찾기 표시','고정 제목과 좌측 닫기 표시의 정렬','좌표 없는 사진 선택 안내를 반환함'],['새 화면이 기존 규칙에서 누락','상단 위치와 고유성 및 이전 앨범 단계','새 회귀 검사 4건을 추가함'],['단계 전환 후 안내 재확인','개인 사진과 앨범명을 규칙에 사용하지 않음','선택부터 저장까지 1회 확인함'] ],288,290,[350,430,370],22);
text(s,'서버에 반영했으며 iPhone 앱을 다시 설치하지 않고 안내 변경을 확인함',75,617,1115,30,22,blue,true);
note(s,['특정 고정 UI변형에 대한 보강이며 임의 앨범과 모든 사진 앱에 대한 일반화가 아님','사용자 기능 확인을 반복 성공률로 확대하지 않음'],['docs/EVALUATION.md','evaluation/results/device-observations.json']);
s=await base(3,'검사 통과와 미측정 성능을 구분해 보고함','새 환경 CI는 재현 가능한 코드 검사를 확인하는 근거임');
table(s,[['검증','결과','남은 확인'],['서버 회귀와 평가 도구','146건과 4건 통과함','실기 반복 성공률은 별도 측정이 필요함'],['통제된 주소 A에서 B 전환','외부 서비스 HTTP 429로 B 발급이 막힘','앱 주소 변경과 전환은 미실행임'],['사용자 효과','고령 사용자 집단 실험은 미수행임','도움 요청 수와 작업 시간 측정이 필요함'],['성능 지표','평균과 상위 지연은 미측정임','기기와 앱 버전별 반복 평가가 필요함'] ],280,327,[300,440,410],21);
note(s,['주소전환은 외부준비 단계차단이며 앱재연결 실패나 성공으로 집계하지 않음','가상의 성능수치와 사용자효과를 만들지 않음'],['docs/EVALUATION.md','evaluation/results/reconnection-attempt.json','docs/VALIDATION_PLAN.md']);
s=await base(3,'아이콘 위치 교환으로 이미지 입력의 역할을 시험함','문자는 같게 두고 카메라와 연필의 A와 B 위치만 교환한 합성 화면 2개임');
await img(s,'evaluation/camera-calibration/layout-1.png',85,272,286,326,'카메라가 A에 있는 합성 평가 화면');
await img(s,'evaluation/camera-calibration/layout-2.png',394,272,286,326,'카메라가 B에 있는 합성 평가 화면');
text(s,'초기 시험',740,281,460,35,26,blue,true,'left','Panel heading');
lines(s,['목표가 프로필 사진 변경인 조건임','이미지 조건도 A와 A에 고정됨','사전 양성 기준을 충족하지 못함'],740,342,460,69,23);
note(s,['실제카카오톡 캡처가 아닌 합성화면임','초기시험은 enum JSON schema, 후속시험은 직접식별+plain JSON으로 조건2개가 함께 바뀜','후속결과로 초기실패를 소급성공으로 바꾸지 않음'],['evaluation/icon-swap-probe/README.md','evaluation/camera-calibration/README.md']);
s=await base(3,'사후 식별 시험은 위치를 구분했으나 보류 기준을 실패함','질문을 카메라 모양 식별로 좁히고 plain JSON으로 바꾼 별도 구성요소 시험임');
table(s,[['합성 화면','이미지와 문구 입력','문구만 입력'],['카메라가 A인 화면','A / 11.748초','A / 3.616초'],['카메라가 B인 화면','B / 12.729초','A / 1.794초'] ],281,220,[360,395,395],24);
text(s,'이미지 조건은 A와 B를 구분했으나 문구만일 때 unknown으로 보류하지 못함',75,536,1115,58,23,'#B00020',true);
text(s,'엄격 전체 기준 실패 / 이미지 호출은 앱의 6초 제한 초과 / 현재 앱에 미연동임',75,607,1115,38,21,'#B00020',true);
note(s,['샘플2개로 일반정확도와 안전성 또는 실앱추가기여를 주장하지 않음','평가 timeout120초이며 실기PiP지연측정이 아님','학습과 가중치교정 없이 프롬프트와출력형식을 사후변경함'],['evaluation/camera-calibration/protocol.json','evaluation/camera-calibration/results-phase-1.json','evaluation/camera-calibration/README.md']);
s=await base(4,'화면 수신과 단계 판단 및 PiP 안내를 통합함','사용자가 현재 단계의 행동을 직접 수행하도록 안내 흐름을 구현함');
lines(s,['실제 iPhone에서 사진 선택부터 최종 저장까지 안내를 1회 확인함','화면 이력과 최신성 검사를 통해 확인과 저장을 구분함','VLM의 실앱 성능 향상과 필수성은 아직 입증하지 못함','고령 사용자 효과와 기기별 일반화는 후속 평가가 필요함'],75,279,1115,76,25);
note(s,['실기기능확인,자동검사,별도VLM구성요소시험의 의미를 함께 정리함','고령자를 위한 목표와 고령자에게 검증된 효과는 구분함'],['docs/EVALUATION.md','docs/VLM_RATIONALE.md']);
s=await base(5,'반복 실기와 보류 안전성 및 지연을 먼저 검증함','현재 작업의 안정성을 확인한 뒤 다른 스마트폰 작업으로 확장할 계획임');
table(s,[['우선순위','다음 작업','판정 근거'],['1','주소 A에서 B 전환과 반복 실기','새 프레임과 PiP 갱신 및 통신 지속 확인'],['2','규칙과 VLM 및 텍스트 조건 비교','잘못된 안내와 보류 및 지연을 함께 측정'],['3','실제 아이콘과 새 화면의 평가 확대','비개인 화면과 중복 후보 및 보안 화면 검사'],['4','고령 사용자와 다른 작업으로 확장','작업 완료와 도움 요청 수 및 사용성 평가'] ],280,330,[180,500,470],22);
note(s,['안드로이드 구현은 초기 대안으로 보존하되 이번 최종발표 검증대상은 같은 iPhone의 화면과PiP흐름임','고정호스트와재연결을 확보한 뒤주소변경검증을 수행함'],['docs/ROADMAP.md','docs/VALIDATION_PLAN.md']);
s=await base(5,'참고 문헌과 재현 자료','논문과 공식 API 문서 및 공개 저장소의 실험 설계를 함께 제공함');
lines(s,['Help Kiosk 2018   고령자 스마트폰 학습 지원 연구','AppAgent 2023   스마트폰 앱 조작을 위한 멀티모달 에이전트','SeeClick 2024   화면 이미지 기반 GUI 대상 위치 추정','Apple ReplayKit과 AVKit   화면 방송과 PiP 공식 API','공개 저장소   github.com/heeyoung1222/LLM_VLM'],75,277,1115,63,23);
text(s,'코드와 고정 평가 설계 및 전체 결과를 LLMfinal 폴더에 제공함',75,616,1115,32,22,blue,true);
note(s,['저장소의실험결과와제약을함께제출하며개인사진과실제인증값은포함하지않음'],['https://www.cs.ubc.ca/labs/edapt/papers/zachary2018.pdf','https://arxiv.org/abs/2312.13771','https://arxiv.org/abs/2401.10935','https://developer.apple.com/documentation/replaykit/rpbroadcastsamplehandler','https://developer.apple.com/documentation/avkit/avpictureinpicturecontroller','https://github.com/heeyoung1222/LLM_VLM']);
p.delete(originals.map(s=>'sl/'+s.id));
if(p.slides.items.length!==20)throw new Error('Slide count '+p.slides.items.length);
await (await PresentationFile.exportPptx(p)).save(path.join(out,'build/candidate.pptx'));
console.log('Created editable 20-slide candidate');
