> **과거 개발 기록:** 당시 상태를 보존한 문서입니다. 최종 현황은 루트 README와 docs/EVALUATION.md를 우선하세요.

## 2026-11-28 0.10 공유 불가 실기·0.11 수정 전달
사용자0.10설치후주소빈칸disabled/공유설정사용불가화면보고. USB installationproxy읽기에서host0.10(10),실제ALTAppGroups/서명appgroup동일·GroupContainers존재확인(AppleID/token출력/저장안함). host무료그룹등록은성공했으나ext서명Info직접조회안됨. 임시PC서명cache없음. 원인완전확정아님/무료미지원단정금지.
수정0.11: group/container는ownBundle.main,legacy주소만embeddedextension에서읽도록분리. isWritableFile추정거절제거/실제원자save+readback으로판정. UIgroup/container오류분리/정상container+설정오류때재저장허용. 하드코딩0.8표시를실제bundle버전으로수정. 독립QA승인,CI46104683437(3becb89)success(native9개포함). ZIP/버전/Info외바이트불변/외부다운로드검증. current011-private-path.txt/개인record에현재링크·A/B주소·해시. appgroup_device_verified/reconnect_device_verified는아직false.
다음사용자는이번앱내부수정으로0.11업데이트필요(기존앱삭제금지/KeepExtensions). 앱연결설정문구부터확인. 이후실제주소save/확장ack/A→별도B영상수신검증이재설치없는성공조건. 어떤실패인지먼저식별하고추측재설치반복금지. 이번실행0%한도예외유효/다음재개8%복귀. 서버A8783·B8786/터널20241·20243/다운로드8784(26380)·20242유지,한도0시전부종료대상.

## 2026-11-28 0.10 재연결 패키지 검증 완료·사용자 설치 대기
CI46103848304(aaf8e8c) success: host/ext컴파일·ad-hocAppGroup표식검증·native기존4+설정정책4·Swift계약통과. 개인configure0.10 ZIP/버전/host+ext MachO XML그룹및ADHOC플래그/프로파일·resource-seal부재/Info외바이트불변/외부다운로드바이트검증. current010-private-path.txt→개인live-run-state.json에download와A/B주소/해시. 현재device group/reconnect_verified=false이며실기성공아님.
A 기존8783/backend48922/reloader+20241/tunnel7951 유지. 별도B 8786/backend12033/20243/tunnel93432 준비,같은DPAPIroles지만별도빈State(frame_id=-1)확인. 다운로드8784세션66084/20242터널5439(60분). 이포트들도한도중지시모두종료대상. start_iphone_relay.ps1에-Port추가,실제B기동검증. 주소/토큰repo기록없음.
다음: 사용자방송/작은창종료→0.10기존앱업데이트/KeepExtensions→앱연결설정에서기본주소변경가능문구확인. 공유불가면추측재설치하지말고AltStore서명그룹/ALTAppGroups/실제container게이트확인. A방송성공/ack읽기확인후종료→B주소를UI저장→안내/방송재시작→B만새JPEG/frame/preview+설정ack일치+PiP실기확인으로재설치없는연결증명. B코드로새IPA를구성하지않는다. 성공하면개인bridge観測先Bへ切替/再開port8786記録、A整理가능.
비차단남은점: 손상runtime파일로refresh실패시패널save까지disabled라기존연결재저장복구UX보완여지있음. 정상원자저장경로는URL/revision만저장하며실기게이트가먼저. 무료계정7일서명갱신은별도제약이며서버주소변경재설치문제와동일시하지않는다. 최초이번업데이트필요이유는기존0.9에runtime설정기능이없어서다.

## 2026-11-28 새 설치 없는 재연결 구현·실기 게이트 전
이전0.9연속안내는사용자가전체정상이라고확인했음. 새우선순위는원거리보다주소만료후재설치제거. 0.10은AppGroup shared config에HTTPS origin+revision만저장,credential기존extInfo유지. host UI/feed는embeddedextension Bundle을사용,extension새방송시runtime우선load+revision ack. 실제컨테이너불가/손상설정은명확실패. 최초1회업데이트후주소저장+방송restart로연결하는목표이며실기무료서명/공유읽기성공전보장금지.
공식AltStore Classic 소스의AppGroup등록/free차단없음/TEAMID mapping/ALTAppGroups기록확인,AltSign은MachOXMLentitlements추출. build는host/ext ad-hoc group entitlements표식넣고XML/adhoc/noAuthority/noembeddedprofile검증후resource seals제외한AltStore재서명입력물생성. Apple프로비저닝성공아님. configure기존resource signature거절유지.
신규native4정책검사포함CI필요. 실제두프로세스그룹공유/확장읽기ack/같은앱에서두서로다른서버주소로영상수신실증이최종게이트. 기존0.9기본표시/안내회귀반복불필요. 새주소가될때마다재다운로드요구말고0.10설정UI로검증한다. AppGroup실기불가시추측재설치중지하고서명profile게이트확인. 현재0.9서버/터널은유지.

## 2026-11-28 단계 보존 적용·저장 뒤 재편집 루프 방지
사용자가이미완료를누른뒤원인부터이후도해결/토큰절약요청. 실제프로필복귀화면인데기존서버는point:프로필편집재시작안내확인. 고유프로필복귀+camera/menu/photo/confirm이력은wait:profile_returned로사진확인만안내,저장성공단정없음. compact프로필도두고유control로인식. 해당34검사와7단계합성연속전이1회PASS.
개발전용--reload-guidance 구현: service_actions가검증된새모듈객체로교체,RelayState/sourceUUID/previous/image유지. 구문·서명검증실패는기존모듈유지. 이전inflight는분석epoch증가로discard,활성fresh현재화면만한큐재분석. returned이력stale역행차단. 독립QA승인,선택86검사통과(hotreload4건포함). 런타임오류전체자동복구기능아님. 감시파일직접편집금지/검사통과후원자교체AGENTS기록.
최종서버한번bootstrap48922/start_iphone_relay.ps1 -ReloadGuidance,기존주소/앱0.9/터널7951·5439유지. 실제운영mtime재로딩1회로loads1→2,이전step보존/source live/이동false확인. 아직실제사진변경새전체흐름종단검증은남음. 사용자재설치필요없고프로필편집부터앱안내만따라사진선택/확인/완료/프로필복귀확인필요. 이후adapter수정은재시작금지. source화면·사진·토큰디스크저장없음.
이번실행0%예외기존지시유지,다음재개는8%기준복귀. 현사용량갱신에서는5시간/주간100%로표시됐으나한도회복을자동재개근거로삼지않고현재사용자승인작업만이어감.

## 2026-11-28 실제 사진 선택 후 중간 확인 화면
실기사진목록은최근항목만있어제목사진선택조건미충족이나이전앨범이력의사진고르기wait안내전달확인. 사진선택후큰사진/검정상하바/우상확인[818,71,943,116]/뒤로·하단편집아이콘인무제목중간화면실기관측. 이전미리보기제목필수규칙으로안내안됐음. 사진흐름이력+고유우상확인+editor/picker/security제외시좌표없는조건부확인wait/confirm:profile_photo_preview추가,다음editor완료와분리.33검사통과/QA승인/실제RAM입력으로새문구반환확인. backend95565에배포했으나재시작으로메모리history초기화됨. 현재livecaption복구/새전체흐름실기성공은미확인. 이전이력초기화한계를숨기지말고다음메뉴관측으로재확립하거나향후안전한context보존재시작설계필요. 사용자사진디스크저장없음. 이번실행0%예외유효.

## 2026-11-28 세 앵커 메뉴 인식 보강
실제custom글자OCR누락+basic행없는메뉴관측으로선택항목필수규칙제거. title/album/하단취소고유·중앙·순서/모달범위검증,optional행인식시기존모호거절유지.32검사통과/QA승인. backend5327로재시작,기존터널유지/새설치없음. 다음실기앨범→사진선택후완료안내확인. 이번실행0%예외계속유효.

## 2026-11-28 이번 실행 한정 0% 예외 재개
사용자이번실행만0%까지승인,다음부터8%중지복귀AGENTS기록. 메뉴custom누락/basic대체/custom우선및중복거절31검사통과/QA승인,backend95153배포. relay7951/download63580/tunnel5439복구. 기존0.9와extension주소만다른개인IPA재설정/bridge이동비활성/외부바이트검증. current09개인포인터/record에현재링크저장. AltServer자동실행포함묶음명령은정책차단되어실행안됨,사용자직접실행필요. 실기재설치/메뉴관측/사진선택후저장안내검증남음. 임시주소내장한계미해결.

## 한도 중지 — 2026-11-28 메뉴 실기 보강 도중
주간잔여7%(5시간36%)확인으로팀전체작업중지. 담당agent둘interrupt,8783/8784/20241/20242 프로젝트서버·터널과프로젝트AltServer종료. 자동재개금지. iPhone방송/작은창은PC종료만으로종료보장안됨.
실기관측: 프로필사진메뉴에서custom항목OCR누락,기본이미지적용OCR존재때문에profile_photo_menu_ambiguous. safe controls title[335,358,662,400],album[255,421,742,465],basic[337,552,662,595],foregroundcancel[436,616,563,663],backgroundcancel[56,72,177,116]. 이미지저장없음.
미배포변경: ios_guidance.py/test_ios_guidance.py에custom대신basic도제3anchor로허용한최초수정,관련30건통과/QA읽기승인. 그러나custom+basic둘다정상OCR될때ambiguous가되는새회귀를root가지적하고수정요청직후중지했다. 최종수정/검사여부미확정. 다음재개는먼저working diff확인: custom고유1개면기존custom규칙사용,custom0개일때만basic고유1개대체;custom중복은basic우회금지. 둘동시정상OCR회귀검사1건필요. QA독립읽기후backend배포. 현재이작은메뉴수정은서버미배포/미커밋.
이전서버수정6d235db는완료: 빠른menu/picker→editor관측이력전달. 실제이번메뉴완전관측이먼저필요. 다음은한도회복후사용자명시재개→사용량확인→로컬변경검토/검사/QA→서버/터널복구→메뉴인식→앨범/사진선택후완료안내실기확인. 임시주소재발급은현재앱주소내장한계로재설치필요할수있으며고정주소해결미완료. 개인current09ポインタとlive-run-stateはローカル保管;토큰/화면repo업로드금지.

## 2026-11-28 사진 선택 후 저장 안내 이력 유실 수정
실제사진선택후editor RAM확인: 고유4OCR편집문맥정상이나서버profile_camera_text로카메라를다시안내. 실제RAM이미지에새adapter를메뉴관측이력조건으로검사해confirm:profile_save/target출력확인(실기전체안내성공과구별).
수정: point:profile_album도고유editor복귀시'원하는사진이면완료'조건부안내허용,카메라이력단독승격금지. 실제OCR메뉴/picker만observed_step표식. RelayState dequeue시같은session/goal최신previous사용. 분석중새JPEG면지난위치/문구는discard하되신선한동일captureUUID의확정OCR관측이력만보존한다. pause/stop/goal/session/TTL/미확인·모델표식/더진행된이력역행차단. 진단previous/result는고정8단계+other만기록.
검증: adapter29건,StateTests9건통과. mockOCR실제adapter→서로다른menu/picker/editor JPEG Event경합과경계검사포함. 현재사용자사진·OCR원문·토큰디스크저장없음. backend세션42676만재시작,relay/download터널유지,새앱다운로드필요없음. 새시작은이미잃은현재이력을추정복원하지않으므로사용자카메라→메뉴관측1회로재확립후앨범/선택후실기안내확인필요. 자동사진선택/저장성공판정안함.

## 2026-11-28 재개 연결 복구
사용자iPhone16 USB기기OK 확인. 기존0.9 endpoint DNS불가/relay HA0, PC일반HTTPS정상. 새relay터널68359(20241), download터널30835(20242), download서버40569(8784), backend14465(8783) 실행. 재빌드없이既存CI46025096501의0.9를재설정. 직전설치IPA와zip entry 비교로 extension Info의endpoint만변경·나머지코드불변 확인. source/bridge token 유지/양역할외부200/이동비활성/ZIP·버전·외부다운로드바이트확인. current09-private-path.txt와개인live-run-state.json에현재설정/다운로드저장. 실제설치·방송재시작아직미진행. 주소내장구조때문에재설치필요하며주소영구화미해결. 다음은기존앱업데이트설치후사진선택직후실제화면·동일frame reason/previous/step을대조해최우선저장안내결함조사. 실기관찰전추정수정없음.

## 다음 재개 최우선 — 2026-11-28 사용자 실기 보고 (지금 수정 금지)
사용자는 0.9 설치 완료 후 실제 앨범에서 사진을 고른 뒤에도, 원하는 사진이면 완료로 저장하라는 단계 안내가 나오지 않는다고 보고했다. 대신 ‘사진 메뉴나 편집 화면을 확인하고 있어요. 새 안내를 기다려주세요.’ 또는 ‘새 화면을 받고 있어요. 새 안내를 기다려주세요.’ 또는 ‘화면을 확인하고 있어요.’가 표시됨. 이 보고는 실제 사용자 관찰이며 원인은 아직 조사하지 않았다. 중간 picker 인식/previous 단계 유지/편집 복귀 OCR/대기 caption 경로 중 어느 부분인지 미확정이다.
사용자 명시 지시: 이번에는 코드 수정·빌드·재설치·추가 실험을 하지 말고 수정 필요사항만 저장한다. 다음번 사용자가 프로젝트 재개를 지시하면 다른 보강보다 이것부터 조사·수정한다. 재개 시 기존팀 원인/QA 담당을 재사용하고 사용량 한도 확인 후, 실제 사진 선택 직후 화면을 RAM으로 관찰하여 단계 전이와 전달 caption을 확인한다. 사용자가 사진을 골랐는지/취소했는지와 저장 성공을 추정하지 않는다. 현재 행동 하나만 안내, 후보없음 상단 경고 금지, 불필요한 재다운로드/반복 테스트 금지 원칙 유지. 수정 후 해당 전이 검증과 실제 안내 확인까지 진행한다.

> **최우선 사용자 지시 — 2026-11-25:** iPhone 우선이다. 실제 검증 가능한 기기는 iPhone 16/13이며 Android를 우선으로 바꾸지 않는다. iPhone 16의 실제 카카오톡에서 동작하는 안내 표시를 검증해야 한다. Android 가상폰 성공과 문서/합성 검사를 iPhone 성공으로 집계하지 않는다. Android 후속 개발·실험은 보류한다. Flutter 전면 전환도 iPhone 표시 경로를 먼저 입증한 뒤 판단한다. 다음 iPhone 후보는 시스템 연속 번호/격자이며, 실제 표시 유지·ReplayKit 포함·직접 터치 후 갱신·음성에 의한 의도치 않은 실행 방지를 각각 검증해야 한다. 현재 성공이 확정된 후보는 아니다.

# 실제 아이폰 원격 안내 — 계정·기기 검증 인계

## 2026-11-28 실제 프로필 편집 페이지의 카메라 단계

사용자가프로필편집을눌렀고왼쪽실시간영상은정상이지만후보없는문구/화면확인중을보고했다. 실제메모리화면에서취소/완료/상태메시지placeholder/배경편집과프로필사진우하단작은카메라를확인했다. 카메라아이콘검출은아직없으므로좌표나확대목표를추정하지않는다. 네고유OCR의정확일치/고유성/배치가맞을때만‘프로필사진오른쪽아래작은카메라버튼을눌러주세요’라는wait텍스트를서버에추가했다. previouswait:photo는유지해개인사진선택을대신하지않는다. 원인/QA검토및ios_guidance20건통과후같은주소backend만반영,실제preview에카메라caption/targetnull복구확인. 앱재설치없음. 다음은사용자카메라1회탭뒤메뉴의실제화면을확인한다. 현재카메라의시각적bbox검출/최종저장/전체흐름완료는미검증이다.

## 알림 제거 후 OCR 별 아이콘 변형 보강

사용자가상단알림을닫고iPhone16방해금지를켰다고확인했다. 방해금지는RESTORE_AFTER_PROJECT.md에종료후원래상태복원항목으로저장했다. 메모리실제OCR에서‘프로필편집’정확상자와‘스 AI 프로필 꾸미기’를관찰했다(별아이콘의단일스오인식). 기존strict decoration본문/고유성/위치/2anchors조건을유지하며관측된단일스prefix만추가허용했다. 스스/뉴스/안내문장과다일치는거절검사했다. 원인/QA검토와ios_guidance19건검사후서버만재시작해적용했다. 실제preview에서[567,73,795,115]와‘프로필편집을눌러주세요’복구확인. 앱재설치/사진저장은없었다. 다음은사용자가실제Kakao프로필편집을1회누른뒤화면수신과다음안내를확인하는것이다.

## 재연결 파일 오류가 자발적으로 해소된 후

사용자가추가수정없이갑자기설치가되어방송/내프로필을열었고작은창에실제프로필이나온다고확인했다. AltStore형식오류원인은여전히미확정이며이를IPA결함수정성공으로보고하지않는다. 새주소에서실제source수신정상(display_validtrue/transport864ms)을확인했지만처음조회후보는없었다. 메모리로만화면을확인하니상단알림이프로필편집영역을가리고있었다. 알림이사라진뒤실제안내확인후프로필편집1회로진행하며배너속개인내용은기록하지않는다.

## 재연결 IPA: AltStore 파일 형식 오류 미확정

사용자가재연결파일을AltStore에서‘올바른포맷아님/파일읽기실패’로보고했다. PC개인IPA와현재외부다운로드모두166115bytes/PKZIP/testzip정상/설정SHA일치/HTTP200/attachment.ipa를확인했다. 독립QA가Payload앱1개,중복·symlink·비정상경로없음,host/extARM64 iPhoneOS실행파일/loadcommand범위/권한/0.8plist정상을확인했다. iPhone에서실제로선택한파일의내용은아직미확인이다. 파일명하이픈을원인으로단정하거나재빌드/추측재설치를하지않았다. 다음필요증거는AltStore Settings→Error Log의최신오류화면(도메인/코드/설명)이며그전추가다운로드반복요청금지.

## 2026-11-27 사용자 명시 요청으로 새 임시 연결 재발급

사용자가‘임시주소다시들고와’라고명시요청해재빌드없이기존0.8검증unsigned를새relay주소로개인재설정했다. 5시간잔여92%확인,QA운영게이트동의. 새relay20241와다운로드20242를발급하고원본SHA/코드불변/hostplist논리동일/0.8flags/source-auth200/observe-movementfalse/배포파일바이트를검증했다. 개인경로 %LOCALAPPDATA%/PhoneGuide/install-ready/20261127-234349-live08, 최신current08-private-path.txt 및live-run-state.json에새주소/다운로드링크저장. 다운로드파일명PhoneGuideCapture-Live08-Reconnect.ipa(1시간)으로옛파일과구분한다. 주소변경마다설치가필요한0.8구조한계는해소되지않았으므로이를숨기지않는다. 앱/시뮬레이터검사와표시시험은반복하지않았다.

## 수시간 후 재개: 기존 임시 주소 만료 확인

사용자가수시간후작은창여는순서를물었다. 재개한도99%. local8783/health정상,20241quicktunnelhostname이설치된Live08주소와일치했으나외부주소DNS11001/HA연결0이었다. PC의일반DNS·HTTPS는정상이고기존터널로그끝에Unauthorized:Tunnel not found를확인했다. 단순휴대폰작은창조작으로해결되지않는임시터널삭제상태다. 같은URL이복구된다고약속하거나아무검토없이새터널/재설치를반복하지않는다. 기존만료relay터널재시도프로세스만종료했고앱/설정/새다운로드는바꾸지않았다.

다음은연결주소교체때마다APK를다시설정해야하는현재구조를해소할운영/런타임설정설계검토가먼저다. 고정주소/계정/도메인은아직확보되지않았으므로무료영구주소가이미있다고보고하지않는다. UI자체순서는Live08앱→1.안내시작→PhoneGuideBroadcast방송시작→카카오톡내프로필이지만현재설치주소로실제안내는연결되지않는다.

## 2026-11-27 두 상태 문구 구분 / 반복 재전송 보강

사용자가실제문구로‘확실한안내위치가없다’와‘새화면수신을기다리고있어요’를확인했다. 전자는유효JPEG/후보없음,후자는정상파싱된display_valid=false이다. 같은USB로그를반복수집하지않고인증된source-preview의실제응답생성snapshot에고정reason counter/전이ring32를메모리로기록했다. bridge/status만관측가능,부모preview/status조회는집계안함,source-preview기존8필드/앱계약/TTL/표시동작불변. heartbeat의고정거절3종만추가집계했다. 계측회귀59건및독립QA통과.

서버초기회복뒤실제host109요청에서transport_timeout12,pending6,ready_no_target12,ready_target71을기록했다. heartbeat image_required는초기1회에서9회로증가했고source전송ID4~5초간격을관찰했다. 동일참조/세션/seq검증을통과해도clear+새capturedAt에409 fullimage를요구하는기존분기가확장의2초재시도대기를유발할수있는경로를확인했다. unknownref/역행seq/다른세션은계속409로거절하고,이미검증된동일JPEG의새캡처또는pending→complete+clear에서캐시이미지를기존단일분석큐로예약하도록보강했다. 새결과전이전후보/지시는없고실제capturedAt증가만시각갱신,lease3초/캡처8초/분석8초/BLE정책불변. cached_heartbeat_analyses는완료가아닌예약수다. 선택64건검사와독립QA통과.

같은publicrelay주소/기존Live08그대로backend만반영했다. 추가observe로캐시를다시지우지않고기본movementfalse상태에서복구했다. 이후121초관찰(host108요청)은초기awaiting_image11,transport_timeout0,capture_timeout0,pending6,ready_no_target3,ready_target88. heartbeat image_required는초기1회이후증가0,캐시예약5회,부모조회오류0. 즉이번관찰에서수신만료/불필요재요청은없었지만pending/분석대기동안후보없는문구는남아있으며모든상태전환이해결됐다고보고하지않는다. 서버응답기록은실제휴대폰렌더증거와구분한다. 증거는build/live08-preview-reasons.json과build/live08-cache-heartbeat-comparison.json의개인정보없는숫자요약이다. 재설치/새APK/전체기본표시시험은하지않았다.

## 2026-11-27 간헐적 대기 패널 추가 보고 / 120초 단일 관측

사용자는보강후약1분안정,약2분쯤검정화면1회후복귀한다고보고했다. 이를완전해결로보고하지않는다. 원인/QA합의하에기존0.8상태그대로서버metadata와host/extension의허용된enum/숫자OSLog를120초1회메모리관찰했다. 결과121초/서버110샘플중invalid0,hostrelay207이벤트중failed0,extensionupload119건중지연>=1500ms/실패0,maxupload84ms,maxtransport1188ms였다. 계측구간에서서버만료/통신오류를재현하지못했다. 사용자실제PiP화면을관찰한것은아니며0.8의짧은패널전환이표본사이에있었을가능성을배제하지않는다.

코드/TTL/설치변경없이관찰을종료했다. raw로그/영상/URL/token/기기ID는저장하지않았고자식수집프로세스둘은종료/회수했다. 정제숫자요약은build/live08-delivery-observation.json에보관. 이보고서는host의실패외이벤트별집계가빠져guide_cleared유무를완전히판정하지못하므로그부재를주장하지않는다. 다음번관측이필요할때는build/observe_delivery.py에추가한host_event_counts/host_clears집계를사용하되지금같은수집을그대로반복하지않는다.

QA결론:다음실제검정화면의문구한줄을사용자에게확인해상태패널/분석대기/출력문제를구분한다. 근거없이lease연장·새설치·원인확정·추가코드변경을하지않는다. 서버pending/raw분리a075584는유지한다.

## 2026-11-27 Live08 실기 수신 성공 / 초기 패널 전환 보강

사용자가0.8설치후실제카카오톡내프로필과프로필편집확대가작은창에나온다고확인했다. 초반약1분은검정수신패널과영상이번갈다가안정화된다고보고해초기속도/안정성보강을요청했다. 실제화면수신·후보·확대표시까지성공한증거이며전체사진변경흐름완료는아니다. 방송API의capture_version='0.6'은확장wire문자열이남은것이므로이를근거로0.8미설치라고오판하지않는다.

원인/QA담당교차검토후서버preview만보강했다. 변경전25회metadata관찰에서display패널4회(2회는최근image/age<8s/transport<3s인데invalid로pending추론,나머지연결lease초과),target20회,maxtransport3493ms,analysis1240ms였다. sample_seq!=image_seq일때최신JPEG도폐기하던분기를고쳐영상표시와목표유효성을분리했다. 최근JPEG+8초캡처나이+3초연결조건이면pending중에도영상표시하되이전후보/누르라는문구는제거하고확인중메시지만보낸다. staticlease/캡처시각/분석8초예산/BLE동작은늘리지않았다. preview에pending_pixels/guidance_valid관측필드추가,0.8이수용하는source_state기존값유지. liveness10건+HTTP/iOS45건=선택55건통과했다.

같은publicrelay주소를유지한채backend만재시작/observe복원해휴대폰재설치없이적용했다. 반영후25회관찰은패널0회/목표25회,maxtransport991ms,analysis1148ms였다. 이구간에는pending샘플도0회였고네트워크조건도더좋았으므로모든깜빡임/초기1분원인을해결했다고단정하지않는다. 다음은사용자눈에실제창안정성확인과직접터치후갱신이다. 아직기존앱그림/60초표시검사를반복하지않는다. 로그/화면원문은디스크/저장소에저장하지않았다.

남은항목:3초lease를넘는전송지터는여전히패널전환가능. 임계값을무작정늘려오래된목표를보존하지않는다. extension에서pixelrender중latestFrame=nil로두어timer가전송을건너뛸수있는경로는향후클라이언트최적화후보다. 이것을이번실기지터의확정원인으로보고하지않으며이를이유로새설치를요청하지않는다. 초기수신지연의정확한전구간계측은아직없으므로부팅/네트워크/분석중하나로단정하지않는다.

## 2026-11-27 실제 안내 연결 0.8 준비

최신재개: 사용자USB연결/진행승인,5시간잔여98%확인후개발/표시시험/빌드를반복하지않고배포준비만수행했다. 원인/QA담당의분리검토후relay8783/터널20241/AltServer/다운로드8784/터널20242복구. 기존출처토큰으로현재주소설정한개인IPA는 %LOCALAPPDATA%/PhoneGuide/install-ready/20261127-103137-live08/PhoneGuideCapture-Live08.ipa 이며 PRIVATE-bridge-setup.json과live-run-state.json을같은개인폴더에보관했다. 원본SHA검증,코드바이트불변/hostplist논리동일/확장연결설정만변경,0.8(8)와DiagnosticOnly=false,출처인증source-preview200,bridgeobserve200/movementfalse,외부다운로드바이트SHA일치를확인했다. 재시작주소고정은여전히미해결이다. 다운로드새링크는live-run-state에만저장(60분유효),예전Diagnostic07/Live08링크재사용금지.

QA가사용자최종설치게이트진행에동의했다. 다음사용자조작은Live08설치(기존앱삭제불필요/확장Keep)→안내시작→PhoneGuideBroadcast방송시작→카카오톡내프로필. 창은하단에두고버튼누르기전확대표시를서버/사용자화면으로대조한다. 기존원본카드/PiP60초시험을반복하지않는다. 실기연결완료라고아직보고하지않았다.

구현/교차검토/빌드 완료: 원격커밋e470de6, CI45862939543 성공. Capture0.8(8)/Bridge컴파일 및 Swift계약검사, iOS Simulator네이티브4개(기존버퍼3+진단→실제모드전환1)가0fail로통과했다. build/ios-run-45862939543/PhoneGuideCapture-unsigned.ipa와live-validation.json에보관했다. host/extensionCaptureDiagnosticOnly=false 확인, SHA256=8c3202e7bf55f7e08dff55aa155396a7fa3a1d44df3ce0a4ba0b07aff05228ab. 기존0.7표시게이트는실기통과했으나0.8실제안내는미설치/미검증이다. 같은CI/기본출력검사를다시하지않는다.

QA권고로showStatus는과거레이어영상을flushAndRemoveImage로먼저지운뒤상태그림을만든다(그림생성실패해도이전목표가남지않음). UI중복stop이원격stop을누락시키지않도록barrier를수정했다. preview루프를지연시키는원격진단POST는제거하고독립로컬OSLog로관측한다. collect_pip_diagnostics.py의live/frameID허용목록검사13건통과. 새로운개인IPA설정/설치요청은아직하지않았다.

다음 재개 지점(다시구현/컴파일하지말것): 사용량확인→필요하면relay8783/터널20241/AltServer재기동→build/ios-run-45862939543의검증된unsigned0.8을현재HTTPS/frame와기존출처토큰으로PC안에서configure_capture_ipa.configure→PRIVATE-bridge-setup.json의command_url도현재주소로갱신→개인IPA의0.8/flagfalse/주소/서명전상태검증→별도Live08파일명으로한번만배포/바이트검증→iPhone16설치→안내시작/방송/카카오톡내프로필→실제수신/확대/터치후갱신확인. 이전출처토큰은개인install-ready/20261126-215116의configuredIPA확장plist에서PC메모리로만읽을수있으며DPAPIrelayidentity와동일하다. 토큰출력/원격업로드금지. 현재quicktunnel이종료되면새주소로설정하므로만료된링크를전달하지않는다. 0.7Diagnostic07다운로드는지금0.8설치에재사용하면안된다.

사용자가 시험 방송/작은 창 종료 후 이어서 진행하라고 승인했다. 시작 시5시간잔여39%. 검증된sharedARGB factory/1Hz/protectiontrue를유지하고 실제안내모드/오프라인표시시험을분리한다. beginLiveGuidance는testing=false/시험이미지/기존후보를지우며 실제수신frame만표시한다. sourceFrameID를host수신과renderer출력요청로그에연결한다. feed.start/stop은epoch로늦은응답UI부활을차단하고, stop통지의정상처리순서를새source-session보다앞에둔다. timeout후서버에서늦게처리되는원격stop까지절대차단하는session nonce는아직없으므로완전한원격경합해결로보고하지않는다.

CaptureDiagnosticOnly=false로실제방송전송경로를복원한다. 0.7의표시시험UI는남기되이빌드에서방송하면PC로전송됨을명시한다. 수신실패/만료/종료는기존화면을상태패널로교체한다. 클라이언트JSON의bool/int/상자/이미지/역행frameID를검증하고개인정보없는네트워크독립로그를남긴다. 모델/OCR/출력방식변경은없다. 새GuidanceModeTests는진단→실제전환후1Hz타이머가시험카드를되살리지않는지실제로검사한다.

중요제약: 고정HTTPS설정주소는확보되지않았다. 이번개인IPA는현재터널주소로한번설정하며터널이종료되어주소가바뀌면재설정/설치문제가남아있다. 주소문제까지해결됐다고보고하지않는다. 토큰/개인설정은원격저장소에넣지않는다. 다음실기게이트는카카오톡실제화면수신→목표확대표시→직접터치후갱신이며앱내표시진단을다시반복하지않는다.

## 2026-11-27 실기 첫 표시 게이트 통과

최신 실기 확인: 사용자가 같은 Diagnostic07에서 진단 전용 Phone Guide Broadcast를 시작하고 홈 화면 약1분 후에도 작은 창의 글씨·색상 띠·프레임 증가가 유지된다고 확인했다. 기본B/protectiontrue의 inline→PiP→배경60초→ReplayKit방송 공존 표시 게이트가 모두 통과했다. 추가 A/B 재시험이나 보호 설정 변경은 요구하지 않는다. 다음 개발 단계는 검증된 공유 버퍼 출력 경로를 유지하며 실제 수신 안내를 연결하는 최소 변경의 독립 검토다. 0.7은 진단 전용이므로 실제 화면 전송/카카오톡 안내 성공은 아직 아니다.

후속 사용자 실기 확인: 작은 창에서도 글씨·빨강/파랑 띠가 모두 보였으며, 홈 배경 상태 약1분 후에도 표시가 유지되고 프레임 숫자가 계속 증가했다. inline/PiP/배경60초 게이트 통과로 기록한다. 다음은 같은 Diagnostic07 설치의 CaptureDiagnosticOnly 방송 공존이다. 아직 원인 확정·실제 카카오톡 안내 완료·화면 전송 성공으로 보고하지 않는다. 동일 빌드/로그 검사를 반복하지 않는다.

사용자가 Diagnostic07의 UIKit 원본 그림과 영상 출력 양쪽에서 글씨 및 빨강·파랑 띠가 보인다고 확인했다. 기본 sharedARGB/protectiontrue 프로필에서 앱 내부 표시가 통과한 증거이며, PiP/배경/방송 공존 성공은 아직 아니다. 다음은 같은 설치에서 ‘작은 창 열기’만 눌러 동일 내용이 보이는지 확인한다. 방송은 아직 시작하지 않는다. 기존 빌드/로그/조사를 반복하지 않는다.

사용자는 중복 실수·작업·불필요한 보고/채팅 출력으로 토큰을 낭비하지 말고 최소 출력 원칙을 지속 저장하라고 지시했다. AGENTS.md에 저장했으며 앞으로 결과/필수 조작/중요 장애/한도 중지만 짧게 보고한다. 팀 업무는 겹치지 않게 나누고 기존 검증 결과를 재사용한다.

## 2026-11-27 재개 / 공유 버퍼 단일 진단

사용자가 iPhone16 USB 연결을 확인해 재개했다. usbmux에서 iPhone17,3/iOS27.2 USB 연결을 확인했고 시작 시 5시간 잔여99%, 주간60%였다. 기존 원인/QA 담당을 재사용했다. 이전의 동일 USB syslog 수집은 반복하지 않았다. -15596의 공식 공개 정의와 이번 검정 창의 인과관계는 여전히 미확정이다.

팀은 IOSurface backing 가설을 우선 시험하기로 합의했다. Apple QA1781은 CVPixelBufferCreate의 IOSurfaceProperties empty dictionary로 backing을 요청하는 방법을 설명하며, CVPixelBufferGetIOSurface의 nil/non-nil로 실제 backing을 구분할 수 있다. 이는 이번 PiP에서 반드시 필요하다는 직접 증명은 아니다. Apple WebKit CVUtilities.mm도 IOSurface pool과 in-memory pool을 이 키로 구분한다. 기존 0.5/0.6은 이 키가 없었다.

0.7은 해결본이 아닌 네트워크 없는 표시 진단이다. GuidanceFrameFactory의 A/B는 ARGB/CGContext/PTS/duration/첨부키가 같고 B만 IOSurfaceProperties를 요청한다. 기본 B, 보호true, 1Hz를 사용한다. BGRA/DisplayImmediately/보호off/2Hz를 함께 바꾸지 않는다. 보호는 별도 고급 분기로만 바꾸고 PiP 실행 중 프로필/보호 변경을 금지한다. trial/session을 분리한다.

교차검토 후 커밋4fd69f2로 CI45858757020을 실행했다. Capture0.7(7)/Bridge컴파일, 실제 iOS Simulator XCTest3개(0fail), Swift계약검사가 통과했다. Native 로그에서 originalARGB surface=false / sharedARGB surface=true를 확인했다. 비정렬67x49 카드의 색상/방향/stride/PTS/첨부키도 통과했다. 산출물 host/extension의 CaptureDiagnosticOnly=true 및0.7(7)를 확인했다. build/ios-run-45858757020/diagnostic-validation.json에 개인정보 없는 검증결과가 있다. 실제 iPhone PiP 성공은 아직 아니다.

검증 담당이 단일 진단 앱 전달에 동의했다. 시작 조건은 기존 화면 방송 완전 종료, 첫 게이트는 UIKit 원본/영상 카드만 비교이며 실패하면 PiP/방송으로 넘어가지 않는다. USB 앱 메타데이터에서 설치본0.5를 확인했다. AltStore 파일 공유 노출이 없어 직접 IPA 전달은 진행하지 않았다. 오프라인unsigned IPA를 별도 Diagnostic07 파일명으로 전달하고 외부 다운로드 SHA256일치를 검증했다. 임시 링크는 로컬 build/diagnostic07-download.json에만 보관하며 만료후재발급한다. 실제 안내 서버는 재시작하지 않았다. 프로젝트 AltServer/다운로드8784/터널20242만 기동했다.

collect_pip_diagnostics.py는 기본45초/최대120초의메모리전용 USB 로그수집기로고정진단allowlist필드와공유오류숫자count만익명화요약한다. output요청과실제표시를구분한다. parser/PII차단/상한/모의자식정리self-test12건통과(스레드시작실패/읽기예외정리추가). 이 도구로 실제장치 로그는아직새로수집하지않았다. 다음 사용자확인은0.7설치후두카드이며, 그후에만정제진단과PiP단계를계속한다.

host는 CaptureRelayFeed를 생성하지 않는다. 같은 고정 카드가 UIKit 원본과 영상 레이어에 각각 표시되며 PiP는 별도 버튼으로 시작한다. 빨강/파랑 띠와 증가 프레임 번호를 확인한다. 원본→영상→PiP→배경60초→ReplayKit 공존 순서이며 실패 시 다음 단계로 넘어가지 않는다. 실제 표시를 frames/ready만으로 자동 판정하지 않는다.

host/extension Info에 CaptureDiagnosticOnly=true를 넣는다. extension은 credential 검증보다 먼저 분기하여 start/pause/resume/end와 video callback 수만 OSLog로 남긴다. 픽셀 접근·JPEG·timer·HTTP가 없어 죽은 터널/토큰/서버 없이 방송 공존을 확인할 수 있다. 이 빌드에서 카카오톡 안내나 화면 전송이 작동한다고 보고하지 않는다.

네트워크 독립 OSLog는 trial/profile/card/단조 시각, frame/enqueue/최장gap, 장면/PiP/window/bounds, IOSurface 유무, 생성 단계 OSStatus, flush 전 layer 오류를 기록한다. 개인정보/계정/URL/토큰/원시 영상은 기록하지 않는다. 실패분기를 단계별로 분리하며 UIKit→영상 변환 코드는 iOS Simulator XCTest에서 실제 실행해 색상·방향·stride·크기·PTS·첨부키·B의 IOSurface backing을 검사한다. 시뮬레이터 통과도 실제 iPhone PiP 성공과 별개다.

근거: https://developer.apple.com/library/archive/qa/qa1781/_index.html ; https://developer.apple.com/documentation/corevideo/cvpixelbuffergetiosurface%28_%3A%29 ; https://raw.githubusercontent.com/WebKit/WebKit/main/Source/WebCore/platform/graphics/cv/CVUtilities.mm .

## 2026-11-26 USB 원인 조사 결과 / 다음 재개 지점

사용자의 ‘진행해’ 승인으로 원인 담당과 QA 담당이 독립 검토했다. 시작 시 5시간 잔여19%, 조사 종료 후9%를 확인했다. 새 구현·빌드·설치·기기 설정 변경은 하지 않았다. 추가 설치 보류와 AGENTS.md의 팀 전체 중지 규칙을 유지한다.

원인 담당이 기존 iPhone16의 PhoneGuideCapture syslog를 40초 동안 1회만 읽고 자동 종료했다. 1,497건 중 CoreMedia/PixelBufferSharing 오류 34건에서 `PixelBufferSharing: signalled err=-15596 at <>:752`를 관찰했다. 코드 의미와 검정 창의 인과관계는 미확정이다. 그 시간에 host suspend/background·decoder 실패·보호 가림 메시지는 관찰하지 못했지만 원인 배제 증거가 아니다. 로그 원문·개인정보·메모리 주소는 저장하지 않았다.

QA 교차 검토: 기존 0.5 host polling/렌더 로그와 서버 access log가 없어 방송 수신과 host 수신/렌더를 구분할 수 없다. 0.6도 CGImage/PixelBuffer/CGContext/포맷/샘플 생성의 실패 guard가 조용히 반환하고, layer 오류를 보존하기 전 flush하며, 진단 전송은 preview 성공 경로에 묶여 있다. ready와 enqueue 수만으로 실제 표시를 판정하지 않는다.

다음 재개 순서:
1. 사용자 재개 승인과 get_usage_limits의 300분 잔여를 확인한다. 8% 이하이면 조사/빌드를 시작하지 않는다.
2. 원인/구현 담당과 QA 담당을 재사용한다. PixelBufferSharing -15596의 공식/공개 1차 자료 의미를 검토하되 인과관계로 단정하지 않는다. 동일 USB 로그 반복 수집부터 하지 않는다.
3. 한 진단 후보의 설계만 먼저 교차 검토한다: 네트워크 없는 고정 글씨/색상 → 앱 내부 → PiP → 배경60초 → ReplayKit 공존. 실패한 단계에서 멈춘다. 네트워크 성공 여부와 독립된 OSLog에 변환 단계/OSStatus, flush 전 layer error, bounds/window, PiP/장면 상태와 단조 시각을 남긴다. URL·토큰·개인 화면은 기록하지 않는다.
4. 판정 기준과 다음 결정이 합의된 뒤에만 최소 진단 코드를 구현·검토·컴파일한다. 현재 0.6을 해결본으로 재설치시키지 않는다. 새 사용자 설치 요청은 개발팀의 준비가 끝난 최종 단계다.

마지막 소스 원격 커밋은 4ee4d16(0.6 빌드 검증 기록), 실행45828106881 성공, local build/ios-run-45828106881이다. 로컬 AGENTS.md와 이 인계의 최신 규칙/조사 기록은 아직 전용 checkout에 동기화하지 않았다. 화면/토큰을 포함하지 않는 문서만 명시적으로 동기화한다. 프로젝트 서비스 식별은 loopback 8783=iphone_relay.py, 8784=serve_iphone_bridge.py, 20241/20242=프로젝트 cloudflared quick tunnel이다. 중지 때 포트 소유 프로세스와 명령을 재확인하며 다른 프로젝트/기기 서비스는 종료하지 않는다. 터널 종료 시 기존 개인 IPA endpoint가 무효가 될 수 있으므로 재개 때 기존 링크를 그대로 재사용하지 않는다.

## 2026-11-26 사용자 지침 변경과 독립 팀 검토

사용자는 개발을 단독 진행하지 말고 개발팀이 함께 판단하며, 불필요한 반복을 금지하고 5시간 사용 한도 잔여 8% 이하에서 일시중지하라고 지시했다. AGENTS.md에 지속 지침을 기록했다. 이번 확인은 300분 창 usedPercent=70, 잔여30%다. 이후 주요 작업 전후 확인하며 조건 충족 시 팀도 함께 중단하고 재개 지점을 저장한다. 자동 한도 초기화·구매는 하지 않는다.

원인 담당과 QA 담당의 독립 검토에서 0.6 추가 설치 요청을 보류했다. 0.5의 PTS와 host clock은 공식 설명상 일치하며 시간축 오류가 확정 원인이 아니다. preventsCapture 역시 캡처 보호 설명만으로 실제 화면 검정의 원인이라고 확정할 수 없다. 0.6은 여러 변수를 함께 바꾼 미검증 후보다. 레이어 ready와 enqueue 횟수도 실제 글씨 표시의 증거가 아니다.

다음 표시 게이트를 먼저 합의했다: 네트워크/방송 없는 앱 내부 고정 글씨·색상 → 같은 내용 PiP → 배경60초 → ReplayKit 동시 실행 → 실제 수신 화면/목표 강조/사용자 터치/중단 처리. 실패한 단계에서 멈춘다. 현재 showDisplayTest는 앱에서 노출되지 않고 진단은 네트워크 수신 성공 경로에 묶여 있어, 기존 빌드에서 원인 지점을 분리할 증거가 부족하다. 사용자에게 새 설치를 요청하기 전에 가능한 읽기 로그 조사와 진단 설계/독립 검토를 마친다. 이번 턴에는 새 앱 빌드·설정 변경·설치 요청을 하지 않았다.

원인 담당은 이미 USB로 연결된 iPhone16(iOS27.2)의 Capture/Broadcast 프로세스 실행과 15초 host syslog 읽기 가능을 확인했다. 추가 신뢰나 사용자 조작을 요구하지 않았고 로그 원문/개인정보는 파일로 저장하지 않았다. CoreMedia/PixelBuffer 로그 존재만으로 출력 성공/실패를 판정하지 않는다. 다음에는 기존 앱 로그에서 프레임 생성/레이어 오류/배경 전환 중단을 분리해 읽기 검토한다.

## 2026-11-26 PiP 실기 확인과 Capture 0.5 보강

### 0.5 실기 결과와 0.6 출력 수정

iPhone16에서 0.5 업데이트 메시지를 수신했고, 실제 카카오톡 편집 후보가 62초/13개 관찰에서 유효하게 유지됐다. 캡처 나이가 58초까지 증가해도 source_state=unchanged로 유지되고, 시계 변경 후 새 캡처도 도착했다. 이것은 서버 안내 유효성의 증거다. 사용자는 작은 창이 실제로도 검정이며 글씨가 전혀 보이지 않는다고 보고했다. PiP 내용 표시 성공은 아니다.

0.6 후보는 preventsCapture=false, BGRA/little-endian 픽셀, DisplayImmediately 샘플 첨부, 2Hz 마지막 렌더 프레임 재출력으로 표시 경로를 보강한다. 원인 하나가 실기로 확정된 것은 아니다. 표시될 안내창에는 청록색 네 면 테두리를 넣고, 서버 OCR/모델 입력에서 그 테두리가 둘러싼 영역만 마스킹한다. 합성 검사에서 이동/축소/부분 재생 컨트롤/단색 사진 거절과 좌표 보존을 확인한다. 실제 창의 리사이즈/가림 조건은 새 실기 게이트다. raw 화면 수신과 안내창 내부 표시는 같은 성공 지표로 취급하지 않는다.

source-view-status는 인증된 출처 역할만 허용하는 엄격한 필드 목록으로 PiP 활성, 레이어 준비/상태/보호 가림, 출력 프레임 수와 수신 안내 수만 보고한다. 이미지·OCR·계정·토큰을 진단에 넣지 않는다. 진단은 이동/클릭을 생성하지 않는다. 다음 검증에서는 ready/obscured/frames/guides와 실제 PiP 글씨/확대 영역을 함께 대조한다.

0.6 Python 98건 통과. 최초 빌드 45827916512는 isReadyForDisplay의 iOS17.4 가용성 검사 누락으로 실패했고 수정했다. 실행 45828106881에서 Capture0.6(6)/Bridge/Swift 계약 검사가 통과했다. build/ios-run-45828106881에 산출물을 보관했다. 서버 수정 적용과 observe 모드 복원, 기존 터널로 개인 설정 IPA 준비를 완료했다. 사용자 기기에 표시되는 글씨 확인은 여전히 남아 있으며 재설치 요청 전에 개발팀 측 다운로드 바이트 일치 검증까지 수행한다.

출력 근거: https://developer.apple.com/documentation/avfoundation/avsamplebufferdisplaylayer/preventscapture ; https://developer.apple.com/documentation/coremedia/kcmsampleattachmentkey_displayimmediately .

사용자가 iPhone16에서 0.4의 작은 PiP 창이 뜬다고 확인했다. 서버 수신 화면에서는 preventsCapture 때문에 PiP 영역이 검은 사각형으로 보이며, 처음에는 상단 편집 버튼을 가렸다. 창을 아래로 옮긴 뒤 상단 편집은 보이지만 아래 나와의 채팅/새 게시물을 가렸다. 실제 OCR의 고유한 상단 ‘프로필 편집’과 중하단 ‘AI 프로필 꾸미기’ 두 상자를 함께 확인하는 경로를 추가했다. 꾸미기 앞 별 아이콘이 > 또는 <로 인식되는 제한된 변형도 허용한다. 실제 수신 화면에서 model_called=false, mode=point, profile_decoration_layout을 확인했다. 원본 사진은 디스크/저장소에 보관하지 않았다. 아직 PiP에 목표 확대가 지속 표시된 실기 성공은 아니다.

0.5는 ReplayKit 콜백에서 즉시 렌더한 독립 CGImage 한 장만 유지하고, 1초 worker가 최신 이미지를 JPEG로 만든다. 이전의 콜백 1초 제한으로 마지막 전환 프레임을 버릴 수 있던 경로를 제거했다. 원래 CMSampleBuffer나 원본 픽셀을 콜백 밖에서 참조하지 않는다. sample_seq/image_seq로 새 화면이 아직 인코딩 중이면 이전 후보를 숨긴다. 같은 캡처 시각을 새 시각으로 바꾸지 않는다.

인증된 0.5 출처의 방송 세션과 최신 샘플/이미지 일치 메시지가 3초 이내 도착할 때만 정지 화면의 시각 안내를 유지한다. 캡처 나이는 그대로 증가하며 fresh=false, display_valid=true, source_state=unchanged와 ‘화면 변화 대기 중’을 표시한다. 이는 새 캡처가 아니라 활성 출처가 보고한 마지막 변경 없는 화면이다. 새 샘플, pause/end, 끊김, 이전 세션의 지연 패킷은 이전 안내를 무효화한다. 중단 콜백 전송은 best effort이므로 서버 lease가 별도로 만료된다. 기존 0.3/0.4 메시지는 이 lease를 만들 수 없다. 모델 한 호출의 8초 예산과 BLE 이동 만료는 늘리지 않는다. 이 수정의 실기 CPU/메모리, 60초 유지, 직접 터치 직후 갱신, 중단 시험은 새 빌드 설치 후 검증해야 한다.

개발 검사: 정지 60초/캡처 나이 보존/단절/인코딩 대기/중단·이전 패킷/세션 변경/구형 클라이언트/역할 분리/느린 분석을 포함한 Python 94건이 통과했다. Actions 실행 45826109599에서 iOS Capture 0.5(5), Bridge, Swift 계약 검사가 통과했다. 로컬 build/ios-run-45826109599에 unsigned 산출물을 보관했다. 기존 실행 중 터널 주소·역할 토큰으로 개인 IPA를 설정했고 외부 다운로드의 SHA256 일치, 서버 health, AltServer 실행을 확인했다. 서버는 observe 모드로 복원했다. 0.5를 iPhone16에 실제 설치하고 60초 안내 유지·터치 후 변경·방송 종료를 확인하는 것은 남아 있다. 주간 잔여는 2026-11-26 작업 중 65%로 확인했으며 잔여 8% 이하 중지 조건을 유지한다. 완료 후 RESTORE_AFTER_PROJECT.md에 따라 개발자 모드·프로젝트 앱 신뢰·AssistiveTouch 등 프로젝트 변경 설정을 복구한다. 기존 VPN은 임의 변경하지 않는다.

공식 수명/렌더 근거: https://developer.apple.com/documentation/replaykit/rpbroadcastsamplehandler/processsamplebuffer(_:with:) ; https://developer.apple.com/documentation/coreimage/cicontext/createcgimage(_:from:format:colorspace:deferred:) .

## 2026-11-21 빌드 검증 갱신

새 비공개 저장소 `heeyoung1222/LLM_VLM`의 `codex/iphone-prototypes`에 소스 업로드를 완료했습니다. Actions [실행 44915793539](https://github.com/heeyoung1222/LLM_VLM/actions/runs/44915793539)에서 두 앱 컴파일·Swift 계약 검사·unsigned IPA 생성이 모두 통과했고 방송 확장의 버전을 맞췄습니다. 계산 무료 사용량 잔여와 Actions 초과 지출 $0 차단은 계정 화면에서 읽어 확인했으며 설정 변경은 하지 않았습니다. 아래의 클라우드 실행 인증이 없다는 이전 제약은 해소됐습니다. 무료 계정으로 서명·설치하고 실제 카카오톡을 안내하는 검증은 남아 있습니다.

## 완료 여부

소스와 Windows 검증 도구를 준비한 상태이며 설치 가능한 서명 앱, 실제 카카오톡 자동 안내 완료본이 아니다. 실제 두 기기에서 확인된 것은 기존 BT Remote의 수동 포인터 이동·터치다. 자녀가 지속적으로 원격 조작하는 방식은 완료 기준에 포함하지 않는다. 부모님 쪽 주 아이폰·보조 아이폰은 Bluetooth 범위 안에 두며 PC는 원격 HTTPS로 통신하도록 구성한다. Android 구현은 별도로 유지한다.

## 개발팀이 준비한 무료 빌드 경로

`python prepare_ios_build.py`가 개인 설정·토큰·기존 프로젝트 데이터 없이 `build/iphone-source-review.zip`을 만든다. ZIP에는 두 앱 소스, AGPL 라이선스, XcodeGen 설정, GitHub Actions workflow, 로컬 IPA 설정 도구와 SHA256 목록만 있다. 저장소 업로드·공개·계정 로그인·유료 등록은 자동으로 수행하지 않는다.

승인된 비공개 저장소에 소스를 올려 표준 macOS runner에서 두 앱 컴파일과 Swift 계약 검사를 실행해 통과했다. 원격 artifact는 하루 보관 뒤 만료될 수 있으나 로컬 `build/ios-run-44915793539/`에 unsigned IPA 두 개를 보관했다. 다시 빌드할 때도 무료 잔여 사용량과 초과 지출 차단을 확인한다. 큰 runner를 선택하지 않는다.

빌드가 통과하면 하루 보관되는 `unsigned-prototypes-NOT-installed` artifact를 내려받는다. Capture IPA에는 비활성 예시 주소만 들어 있어 바로 방송에 사용할 수 없다. `configure_capture_ipa.py <unsigned-input.ipa> <new-configured.ipa> --endpoint https://HOST/frame`로 **PC 안에서** source 토큰을 입력한다. 이 도구는 서명 전 확장 Info.plist만 바꾸며 Apple 계정·비밀번호를 받지 않는다. 서명된 IPA 수정은 거절한다. 설정 후 IPA는 개인 연결 토큰을 포함하므로 공개 저장소·공개 artifact로 올리지 않는다.

## 사용자만 직접 할 수 있는 작업

저장소 인증·빌드는 개발팀이 처리했다. 남은 소유자 작업은 Apple 구성 요소 설치의 Windows 관리자/약관 승인, Apple 계정 인증, USB 연결·컴퓨터 신뢰·개발자 모드, 무료 서명 도구의 기기 설치 승인과 화면 방송 시작 동의다. Apple 암호를 채팅이나 코드에 적지 않는다. AltStore Classic의 Windows 공식 설치 절차에 따라 검증하며 방송 extension을 제거하면 화면 입력 기능이 없어지므로 유지해야 한다. 사용자가 두 기기에서 무료 서명 앱 실행과 iPhone 16 방송 수신, 수동 포인터 이동을 확인했다. 자동 안내 정확도는 아직 실기 검증 전이다. Personal Team 7일 갱신 부담을 숨기거나 영구 무료 배포처럼 설명하지 않는다.

## 설치 후 개발팀과 확인할 순서

1. 주 폰에서 방송 시작→실제 카카오톡으로 전환→새 프레임 자동 수신 증거. 수동 캡처 업로드는 사용하지 않는다.
2. 보조 폰에서 요청 음성·명령 수신→9개 위치 포인터 오차 측정. 포인터 속도·회전·연결을 바꿨을 때 잘못된 안내를 중지하는지 확인한다. BLE 큐 수신 ACK와 실제 포인터 도착은 다르다.
3. PC와 부모님 쪽 Wi-Fi를 분리해 인터넷 왕복 시험. 터널 종료/재접속/화면 잠금/앱 복귀/방송 중단을 확인한다.
4. 실제 카카오톡의 글자·아이콘 탐지와 사진 선택 대기→미리보기→사용자 완료 확인을 검증한다. 현재 글자 없는 버튼 위치를 추정해서 표시하지 않는다.
5. clear/wait는 시스템 커서를 숨기지 못한다. 보조 폰에서 이전 커서를 누르지 말라는 음성·화면 경고를 주지만, 어르신에게 충분한지는 별도 사용성 검증이 필요하다.

## 남은 개발 제약

아이폰 자동 포인터 정밀 보정, 글자 없는 아이콘의 신뢰할 수 있는 탐지, 최종 결과 확인, 캡처 앱 설정을 무료 서명 제약 안에서 매번 재설치 없이 변경하는 UX는 완료하지 못했다. 현재 capture endpoint를 바꾸려면 IPA 재설정·재서명/설치가 필요하다. 인증·실기 확인 없이 "모든 개발 완료, 사용자 확인만 남음"으로 보고하지 않는다.

공식 참고: [AltStore Windows](https://faq.altstore.io/altstore-classic/how-to-install-altstore-windows), [Apple 무료 계정](https://developer.apple.com/help/account/basics/about-your-developer-account/), [GitHub Actions 과금](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## 2026-11-24 실제 화면 보강

현재 카카오톡의 오른쪽 위 프로필 편집과 아래 나와의 채팅·새 게시물 배치를 OCR 상자로 확인한다. 말풍선이 ㅇ으로 인식되는 경우를 제한적으로 허용한다. 실제 제공 화면의 탐지와 회귀 검사 55건이 통과했다. 개인 사진은 저장소에 넣지 않았다.

Capture 0.2는 ReplayKit 콜백 안에서 JPEG 인코딩을 끝내며, 메모리의 마지막 JPEG를 1초 간격으로 전송한다. 정지 화면의 전송 유지 목적이며 반복 전송은 새 화면 캡처의 증거가 아니다. 일시정지·종료 때 캐시와 요청을 폐기한다. 네이티브 빌드와 기기 재설치 후 정지 화면 유지·화면 전환·방송 종료 시험이 필요하다.

## 2026-11-25 전송 중단 점검

USB로 iPhone 16의 Capture 0.2(2) 설치를 확인했다. 실제 카카오톡 프로필 프레임과 편집 버튼 인식이 서버에 도착했다. 이후 localhost.run 로그에서 무료 대역폭 제한으로 지연 60초/분, 기존 도메인 제거와 새 도메인 발급을 확인했다. 이는 전송 지연과 기존 주소 무효화의 증거이며, iOS 방송 자체 종료 원인은 확정하지 못했다. 프로젝트 관련 신규 crash/JetSam 보고서는 발견하지 못했다.

0.3은 최초 또는 변경 JPEG만 전송하고 서버가 확인한 동일 JPEG는 SHA256 참조와 캡처 시각만 전송한다. 전송 성공 나이와 실제 캡처 나이를 구분하며, 같은 캡처 시각을 재전송해도 안내 만료를 연장하지 않는다. 서버 재시작/목표 변경으로 참조를 잃으면 409 후 새 JPEG를 요구한다. 실패 요청은 최대 16초 재시도 대기를 적용하며 URL·토큰·화면 내용을 기록하지 않는 상태코드/소요시간 로그를 추가했다. 58건 회귀 검사 통과. 네이티브 빌드 및 기기 실증은 별도 확인한다.

무료 임시 도메인은 장시간 원격 지원 기반으로 적합하지 않다. 대역폭 절감이 도메인 자동 변경을 해결하지 않으며, 안정 주소가 확보되기 전 추가 설치를 사용자에게 반복 요청하지 않는다.

## 2026-11-25 시계 차이와 재안내

USB lockdown date와 PC UTC 비교에서 약 4초 시계 차이를 관찰했다. 0.3 frame_id는 발신 시각(epoch ms)이므로 같은 기기 frame_id-captured_at 차이로 전송 시점 캡처 나이를 계산하고 수신 이후 경과를 더하도록 서버를 보정했다. 절대 시계 차이 때문에 TTL이 짧아지는 문제를 피한다. 네트워크 수신 전 지연은 이 추정치에 포함되지 않으며 전송 지연 검증은 별도 필요하다. 정지된 캡처 시각만 반복하는 heartbeat는 여전히 안내 수명을 연장하지 않는다. 시계 차이 회귀 포함 59건 통과.

Bridge는 보정 전에 본 command_id를 seen에 넣어 보정 후 동일 명령을 다시 실행하지 않는다. 이 경우 서버 목표를 새로 발급해 ID를 갱신해야 한다. ACK는 실제 이동 성공 증거가 아니다. 사진 공유 등으로 앱이 백그라운드에 가면 polling과 보정이 중지되는 현재 UX도 남아 있다.

## Bridge 0.2 진단 보강

아이폰 13이 인증된 /bridge-status로 Bluetooth 연결 기기 수, 보정 유효 여부, 명령 ID, 이동 단계, 시도/큐 수락/거부 횟수를 보낸다. PC는 수신 나이도 확인한다. 화면·사진·OCR·토큰·장치 식별자는 진단에 포함하지 않는다. 세션 UUID와 증가 순번으로 뒤늦게 도착한 이전 메시지는 거절한다. 허용 필드 이외 데이터도 거절한다. UI에는 연결/이동 상태를 한국어로 표시하고 서버 응답 표시를 자동 갱신한다. CoreBluetooth 수락은 물리 포인터 도착 증거가 아니다. 진단이 제어 명령을 생성/재실행하지 않도록 검사했다. Python 회귀 검사 62건 통과. 새 Bridge 설치 후 실기 확인이 필요하며 Capture 0.3 재설치는 필요 없다.

Bridge 0.2 추가 수정: 보정/연결이 없어 실행하지 못한 move는 소비(seen 등록)하지 않는다. 기준 확인 뒤에도 아직 유효한 명령이면 한 번 실행하고 등록한다. 만료/잘못된 명령은 계속 거절한다. 보정 전 수신만으로 명령이 사라지는 문제를 줄이며 자동 재보정이나 자동 클릭은 추가하지 않는다.

## 2026-11-25 포인터 표시 실패 이후의 검증 상태

사용자는 자동 가리기를 끈 화면을 제공했고, Bridge 0.2에서 host_count=1, calibrated=true, 전송 시도 85/수락 85/거부 0을 관찰한 뒤에도 포인터가 사라졌다고 보고했다. 표시 유지 성공은 확인하지 못했다. 이후 같은 목표에 대한 상대 이동량이 0이면 send 루프가 실행되지 않은 채 queued가 될 수 있는 경로도 확인했다. 수락/queued를 물리 위치나 표시 유지의 증거로 취급하지 않는다.

사용자에게 보정·설정·설치를 반복 요청하는 대신 PC 조회 전용 진단 화면을 추가했다. loopback 전용 임시 capability URL로 수신 JPEG, 캡처 나이/연결 메시지 나이, OCR 후보 상자, BLE/보정 및 전송 횟수를 대조한다. 이미지·토큰을 로그나 디스크에 남기지 않는다. 브라우저에 역할 토큰을 내보내지 않으며, proxy는 status/preview GET만 허용하고 다른 Host와 경로를 거절한다. UI의 상자는 AI가 찾은 후보이고 실제 iPhone 포인터 표시 여부는 항상 미확인으로 표시한다. 오래된 화면은 이전 수신 화면으로 표시하고 후보 상자를 숨긴다.

서버는 재시작 때 자동 이동을 기본 차단한다. 인증된 /observe는 화면 분석만 수행하며 point 결과도 wait로 변환한다. 일반 /goal 요청은 명시적 안내 시작으로 이동을 허용하므로 검증 중 호출하지 않는다. 조회 API 자체로 이동/클릭/보정은 실행되지 않는다. 출처 역할 토큰이나 인증 없는 사용자는 preview를 볼 수 없다. 중지 시 미리보기 이미지도 폐기한다. 경합·만료·역할 분리·미리보기·loopback proxy를 포함한 검사 68건 통과.

현재 PC 진단 화면에서 실제 프로필 수신과 Bluetooth 연결/보정 데이터 갱신을 확인했다. 포인터 상시 표시의 원인과 해결은 여전히 미확정이다. iOS의 타 앱 위에서 시스템 포인터를 표시·유지했는지 앱이 검증하는 기능은 구현되어 있지 않다. 이 검증을 단순한 큐 수락으로 대체하거나 사용자에게 해결됐다고 보고하지 않는다. 이번 서버/PC 변경은 기존 Capture 0.3 및 Bridge 0.2를 사용하며 휴대폰 재설치를 요구하지 않는다.

## 2026-11-25 대안 검토와 Flutter 판단

팀을 나눠 공식 Apple/Android/Flutter 문서와 기존 구현을 검토했다. Flutter는 공통 UI·접근성 화면·음성 입력 흐름과 코드 재사용에 유용하지만 platform channel/native interop도 결국 각 OS의 공개 API를 호출한다. Flutter로 재작성하는 것만으로 다른 앱 위 iOS 포인터 표시 제한이나 불명확한 실제 표시 상태가 해결되지는 않는다. 먼저 플랫폼별 표시 경로를 입증하고, 그 기능을 Flutter에 연결하는 순서가 적절하다. 기존 앱에 Flutter를 점진적으로 추가할 수 있어 전면 재작성을 시작하지 않았다.

Android14의 별도 실험 패키지 android-assistive-lab(guide.assistive.lab)을 만들었다. 인터넷·자동 클릭·제스처 기능은 없고, 가상 com.kakao.talk의 유일한 ‘프로필 편집’ 접근성 노드 상자로 빨간 타원을 그린다. takeScreenshotOfWindow로 대상 창만 캡처해 자기 오버레이 재캡처를 피하는 구조를 시험했다. 가상 AVD에서 개발팀 테스트 설정으로 접근성 서비스를 활성화했으며 실제 사용자 기기의 승인 절차를 우회한 배포가 아니다. 실제 폰은 명시적 동의가 필요하다.

실제 OS 창/픽셀 검사 결과: 두 화면 캡처 사이 61.43초 동안 타원 유지, 디스플레이 캡처 빨간 픽셀 23,336개, 대상 창 캡처 빨간 픽셀 0개. 타원 안을 가상 사용자 터치로 눌러 fixture EDIT 전환과 기존 타원 제거를 확인했다. 다른 앱 전면에서도 타원이 제거됐다. 근거는 android-assistive-lab/validation-results.json이며, 시험 APK hash와 범위를 기록했다. 이는 실제 카카오톡·어머니 폰·인터넷·AI 전체 안내 성공이 아니다. 모친 기기 버전, 실제 노드 접근성, HTTPS/기기 인증, 음성·원격 전체 경로가 남아 있다. 기존 MediaProjection 구현에는 자기 캡션 재캡처 위험과 인증 없는 /guide가 있어 그대로 외부 공개하지 않는다.

iOS 대안은 공식 Voice Control의 연속 번호/격자 표시를 별도 검증하는 것이다. numbered_guidance.py와 test_numbered_guidance.py는 이미 검출된 번호와 버튼 상자의 유일한 포함 관계, 중복/모호함 거절, 프레임·세션 변경 시 이전 답변 폐기를 합성 데이터로 검사한다. 16건 통과했으며 실제 번호 검출기나 Voice Control 제어가 아니다. KakaoTalk에서 60초 표시, 화면 전환·직접 터치 후 유지, ReplayKit에 번호 포함, 듣기 중지 상태 표시 유지, AI 음성이 자동 터치로 오인되지 않는지 모두 실기 검증 전이다. PiP와 FaceTime을 자율 AI의 임의 위치 오버레이 성공으로 집계하지 않는다.

공식 근거: https://docs.flutter.dev/platform-integration/platform-channels , https://docs.flutter.dev/add-to-app , https://developer.android.com/reference/android/accessibilityservice/AccessibilityService , https://support.apple.com/ko-kr/111778 .
사용자 한도 조건: 주간 잔여 8% 이하에서 작업을 중지하고 현재 상태를 기록한다. 최근 확인은 사용85%, 잔여15%였다.

## 2026-11-25 iPhone 실제 서비스 역추적: PiP 시각 안내 후보

TeamViewer 공식 Visual Guidance KB와 App Store 15.60.1(2024-11-26) 기록에서 화면 방송과 PiP 확대 안내가 iPhone에 제공됨을 확인했다. 공식 KB는 Mobile Device Support add-on 대상이므로 구매 없이 무료로 쓸 수 있다고 보고하지 않는다. 내부 소스/API/entitlement는 비공개여서 우리 구현과 같다고 단정하지 않는다. FaceTime 표시는 Apple 문서상 몇 초 뒤 사라져 지속 표시 근거로 채택하지 않는다.

공개 유사 소스: Chedrian07/afm-screen-translator(MIT)는 ReplayKit→Vision OCR→번역→AVSampleBufferDisplayLayer PiP 위치 지도를 구현한다고 설명한다. App Groups 공유 메모리와 PiP 생명주기, 자기 PiP 재캡처 echo 억제가 중요하다고 명시한다. 소스는 확인했으나 우리 기기에서 원 프로젝트를 실행한 증거는 없다. getsidetrack/swiftui-pipify와 videosdk-live/videosdk-ios-pip-mode-example도 표준 sample buffer PiP 구조의 참고 사례다. 임의 UIWindow로 원래 KakaoTalk 버튼 위에 그리는 방식과 PiP 안 확대 안내는 다르다.

Capture 0.4 후보 소스를 준비했다: 기존 ReplayKit extension과 동일 source-role 설정을 사용하고, host는 source-session/source-preview로 실제 수신 JPEG와 OCR 목표 영역을 받아 공개 AVKit sample-buffer PiP에 축소 화면·확대 영역·설명을 렌더한다. 별도 BLE·보정·보조폰은 이 표시 경로에 필요하지 않다. 카메라 위장, 비공개 API, 새 App Groups 설정을 사용하지 않는다. 자체 layer preventsCapture를 켰지만 PiP에서의 실제 재캡처 제외/검은 가림과 화면 인식 영향은 반드시 실기 확인한다. source-preview는 source-role만 허용하고 다른 기기 진단을 노출하지 않는다. 오래된 입력·실패는 기존 화면/강조를 폐기하는 상태 패널로 전환한다.

첫 실기 게이트: iPhone16 카카오톡 전면에서 PiP 60초 유지, 실제 목표 확대/강조, 직접 터치 후 갱신, 방송과 PiP 공존·자기 영상 재분석 방지, 창 닫기/방송 종료 시 이전 안내 폐기. 컴파일은 실기 성공이 아니다. 3일 계획은 1일차 이 표시 경로의 단일 게이트, 2일차 프로필 편집→사진 선택 대기→적용 흐름, 3일차 다른 네트워크·종료·재연결·사용성 검증으로 제한한다. 원래 버튼 위 직접 원이라는 조건을 충족했다고 주장하지 않는다.

근거: https://www.teamviewer.com/en-us/global/support/knowledge-base/teamviewer-remote/mobile/enhance-ios-remote-support-with-remote-guidance/ ; https://apps.apple.com/us/app/teamviewer-quicksupport/id661649585 ; https://github.com/Chedrian07/afm-screen-translator ; https://github.com/videosdk-live/videosdk-ios-pip-mode-example ; https://developer.apple.com/documentation/avkit/avpictureinpicturecontroller/contentsource-swift.class/init(samplebufferdisplaylayer:playbackdelegate:) .

### 5시간 잔여8% 도달: 팀 전체 일시중지
2026-11-26 get_usage_limits의 300분 usedPercent=92, 잔여8%를 확인해 작업을 중단했다. 원인/QA 에이전트는 모두 완료 상태를 확인하고 중지 처리했다. USB 1회 수집은 이미 자동 종료됐다. 이후 코드 수정/조사/빌드/새 설치를 진행하지 않았다.
중단한 프로젝트 프로세스: 8783 / python.exe / 18260, 8784 / python.exe / 6840, 20241 / cloudflared.exe / 19944, 20242 / cloudflared.exe / 22392, Project AltServer / 18424.
중지 후 남은 프로젝트 listener 포트: .
재개는 사용자 지시와 한도 확인 후 위 재개 순서를 따른다. 서버/터널/다운로드 및 프로젝트 AltServer는 다시 준비해야 한다. 기존 임시 다운로드 주소와 IPA의 임시 endpoint 유효성을 가정하지 않는다. iPhone 화면 방송/작은 창은 PC 프로세스 종료만으로 종료를 보장할 수 없으며, 휴대폰 설정은 변경하지 않았다.

### 2026-11-27 한도 일시중지
300분usedPercent=93/잔여7%확인으로팀전체작업중지. 원인/QA담당완료상태확인후interrupt. CI45862939543이미success종료, 미완료원격빌드없음. 중단프로세스: 8783/11260/python.exe, 8784/21448/python.exe, 20241/9172/cloudflared.exe, 20242/26952/cloudflared.exe, ProjectAltServer/20572. 남은프로젝트listener: . 0.8unsigned검증산출물/소스e470de6보존, 개인endpoint설정/실기설치미진행. 최신이인계문서는로컬저장했으며다음재개때전용checkout에명시적으로동기화한다. 자동재개하지않음. 다음은바로위0.8재개순서를따르고재빌드반복금지.

## 2026-11-28 프로필 사진 단계 안내 누락 보강
사용자 실기: 카메라 메뉴→앨범→사진 선택→편집 완료 후 새 사진의 프로필 복귀를 주 담당자가 RAM 화면으로 확인. 다만 앱 안내는 카메라 외 누락되어 채팅 수동 안내에 의존했음. 이를 앱 전체 자율 안내 성공으로 집계하지 않는다.
수정: ios_guidance.py의 실제 메뉴(프로필 사진 설정/앨범에서 사진·동영상 선택/커스텀 프로필 만들기) 전경 우선 OCR 규칙, picker 선택 대기, picker 이력 후 편집 복귀 시 원하는 사진 여부를 직접 확인하고 완료를 누르라는 조건부 저장 안내. camera/menu/picker anchor 재사용 제거로 모달 전환의 분석 생략 방지. 사진 선택과 취소는 구분하지 않으며 저장 성공 자동 판정 없음. 아직 미관찰인 사진 선택 후 중간 확인 화면의 버튼 위치는 추정하지 않는다.
검증: 관련 unittest 26건 통과, 독립 QA 승인. 합성 OCR→실제 analyze_ios→RelayState.preview 4단계 통합에서 previous/caption/candidate 전달, 모델 호출 0회와 BLE 이동 없음 확인. 실제 기기에서 수정 후 전체 안내 문구 표시는 다음 검증 과제.
배포: 기존 8783 backend만 재시작(세션27027), 20241 터널 유지. 기존 0.8 설치 그대로 사용하며 새 다운로드 불필요. 다음은 iPhone16 프로필 편집을 열고 앱의 단계 안내를 따라 메뉴/앨범/선택 후 문구를 확인한다. 미관측 중간 확인 화면은 누르기 전에 RAM으로 관찰해 보강한다. 사용자 화면·비밀키 저장 없음.

## 2026-11-28 단계당 행동 하나와 PiP 경고 제거 (0.9)
사용자 요청: 텍스트 안내가 나오면 상단의 후보없음 경고를 함께 표시하지 않고 현재 행동 하나만 안내. AGENTS.md에 영속 기록. Python 문구의 camera/저장 대안 동시나열 제거, camera는카메라만·picker이력후editor는원하는사진이면완료저장만. 미관측선택성공추정없음. 관련26검사통과, 독립QA승인. backend 세션14465 반영, 기존20241relay터널유지.
Swift feed는 후보없음 경고제거, trim한caption만 넓은영역에표시하고 empty는중립대기. 후보있으면기존확대영역유지. stale/연결실패clear 불변. 앱0.9(9), commit d3a58df, CI46025096501 success(기존native/Swift검사포함). unsigned/configured ZIP/version/source인증/외부다운로드바이트검사통과. iPhone실제업데이트/표시검증은아직안됨. 새설치가필요한이유는기존앱에박힌경고문구변경이기때문임.
개인파일포인터 build/current09-private-path.txt, private live-run-state.json에다운로드와해시. 개인데이터repo업로드없음. 다운로드세션34775(8784), 기존20242터널, 60분링크. 다음사용자는iPhone16에서0.9를기존앱업데이트로설치(확장유지),방송/PiP재시작후프로필편집에서카메라안내한문장+상단경고없음확인. 기본색상카드/60초시험반복불필요. 설치전기존화면방송/작은창종료필요. 동작검증전실기성공으로보고하지않는다.

## 2026-12-15 최종 제출 구조 검증

- 정확한 `LLMfinal` 폴더에 앱·서버 코드, 공개 데이터·정답·실험 결과, 문서, 업데이트 발표자료 PPTX·PDF 및 제작 소스를 포함함
- 제출 파일만 별도 복사한 환경에서 코어 146건·평가 4건·재현 도구 3건 통과함
- 별도 합성 OCR/규칙 재실행 6/6 기대 출력 일치, 3개는 올바른 판단 보류이며 실제 기기 성공률이 아님
- GitHub Windows 자동 검사 49351164929 및 macOS iOS 빌드·시뮬레이터 검사 49351165189 성공 확인함
- 자세한 실행 범위는 `../REPRODUCE.md`, 최종 확인은 `../docs/SUBMISSION_CHECK.md` 참조
- 제출 폴더: https://github.com/heeyoung1222/LLM_VLM/tree/codex/iphone-prototypes/LLMfinal
- 비공개 저장소의 교수님 열람 권한은 별도 확인이 필요함
