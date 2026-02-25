# 🔄 Shift Sync 
 
 구글 스프레드시트를 활용한 **팀원별 업무 할당 및 실시간 마감(체크박스) 동기화 데스크톱 애플리케이션**입니다. 
 관리자가 마스터 시트의 업무 리스트를 개인별로 분류하여 전송하면, 스마트폰이나 PC에서 각 근무자가 본인의 탭(시트)에 들어가 간편하게 업무 마감을 체크할 수 있습니다. 
 
 ![Version](https://img.shields.io/badge/version-v4.4-blue.svg) 
 ![Python](https://img.shields.io/badge/python-3.8%2B-green.svg) 
 ![UI](https://img.shields.io/badge/UI-CustomTkinter-blueviolet.svg) 
 
 --- 
 
 ## 🖥️ 프로그램 화면 (Screenshot) 
 ![Shift Sync Main Screen](2026-02-25%2021%2015%2057.png) 
 
 --- 
 
 ## ✨ 주요 기능 (Key Features) 
 
 * **🎨 세련된 UI (`CustomTkinter`)**: 둥근 모서리와 현대적인 색감의 디자인 제공. 
 * **⚙️ 환경설정 창 통합**: 별도의 창 없이 메인 화면에서 직관적으로 설정을 관리할 수 있도록 개선. 
 * **📑 개인별 시트(탭) 자동 분리 및 생성**: [전송] 버튼 클릭 시, 원본 데이터의 담당자를 분석하여 하단에 `이름(근무요청)` 형태의 개별 탭을 자동 생성 및 초기화. 
 * **🌈 탭 색상 자동 배색**: 생성된 개인별 탭에 눈에 띄는 파스텔톤 색상을 자동으로 칠해주어 시인성 극대화. 
 * **🔄 양방향 실시간 동기화 (Apps Script 연동)**: 개인 시트에서 업무 마감(체크박스) 시 원본 시트에 즉각 반영되며, 반대로 원본 시트에서 체크해도 개인 시트에 동기화. 
 * **🔗 동적 주소(URL) 저장**: 대상 구글 시트 주소가 바뀌어도 프로그램 내에서 바로 입력 및 저장이 가능하여 유연성 확보. 
 * **📝 직관적인 요청사항 수정**: 리스트 더블클릭 또는 하단 전용 입력란(안내 문구 포함)을 통해 개별 업무의 요청사항을 쉽게 수정 후 전송 가능. 
 
 --- 
 
 ## 🚀 시작하기 (Getting Started) 
 
 ### 1. 실행 파일(.exe)로 바로 사용하기 
 파이썬 환경을 구축할 필요 없이, 우측의 **[Releases]** 탭에서 최신 버전의 `ShiftSync_v4.4.exe` 파일을 다운로드하여 실행하세요. (실행 시 콘솔 창이 뜨지 않는 단일 파일입니다.) 
 
 ### 2. 소스 코드로 직접 실행하기 (개발자용) 
 파이썬이 설치되어 있다면 아래 패키지를 설치한 후 스크립트를 실행할 수 있습니다. 
 ```bash 
 # 필수 라이브러리 설치 
 pip install pandas gspread google-auth customtkinter 
 ```
 
 # 프로그램 실행 
 ```bash
 python gui_main.py 
 ```
 
 ⚙️ 사전 설정 (구글 시트 연동) 
 이 프로그램이 정상 작동하려면 구글 서비스 계정(JSON 키)과 구글 시트 내의 앱스 스크립트 설정이 반드시 필요합니다. 
 
 Step 1. 구글 서비스 계정 (JSON 키) 등록 
 구글 클라우드 콘솔에서 발급받은 서비스 계정의 JSON 키 파일(또는 텍스트)을 준비합니다. 
 
 타겟팅할 구글 스프레드시트의 우측 상단 [공유] 버튼을 누르고, 해당 서비스 계정의 이메일 주소를 '편집자' 권한으로 초대합니다. 
 
 프로그램 실행 후 [JSON 키 설정]을 통해 키를 등록합니다. 
 
 Step 2. 구글 Apps Script 연동 (체크박스 동기화 핵심) 
 원본 시트와 개인별 탭 간의 실시간 체크박스 연동을 위해 시트에 스크립트를 심어주어야 합니다. 
 
 사용할 구글 시트 상단 메뉴에서 **[확장 프로그램] ➡️ [Apps Script]**를 클릭합니다. 
 
 기존에 적혀있는 코드를 모두 지우고, 아래의 양방향 동기화 코드를 복사하여 붙여넣고 저장(💾)합니다. 
 
 <details> 
 <summary><b>💻 Apps Script 코드 보기 (클릭하여 펼치기)</b></summary> 
 <div markdown="1"> 
 
 ```javascript 
 function onEdit(e) { 
   if (!e || !e.range) return; 
 
   var sheet = e.source.getActiveSheet(); 
   var sheetName = sheet.getName(); 
   var range = e.range; 
   var val = e.value; 
 
   if (val !== "TRUE" && val !== "FALSE") return; 
 
   var orgNames = ["근무표의 사본", "근무표사본", "근무표"]; 
   var isOrgSheet = orgNames.indexOf(sheetName) > -1; 
 
   // 1. [원본 시트] 에서 체크했을 때 -> [해당 담당자 이름(근무요청) 탭] 으로 동기화 
   if (isOrgSheet) { 
     var row = range.getRow(); 
     var col = range.getColumn(); 
     
     if (row < 6) return; 
 
     var dateVal = sheet.getRange(row, 1).getDisplayValue(); 
     var shopVal = sheet.getRange(row, 2).getDisplayValue(); 
     var assignee = sheet.getRange(row, col - 1).getDisplayValue(); 
     var taskName = sheet.getRange(3, col - 1).getDisplayValue(); 
 
     if (!dateVal || !assignee) return; 
 
     var targetSheetName = assignee + "(근무요청)"; 
     var targetSheet = e.source.getSheetByName(targetSheetName); 
     
     if (!targetSheet) return; 
 
     var data = targetSheet.getDataRange().getDisplayValues(); 
     var isFound = false; 
 
     for (var i = 1; i < data.length; i++) { 
       if (data[i][0] === dateVal && data[i][2] === taskName) { 
          targetSheet.getRange(i + 1, 6).setValue(val === "TRUE"); 
          isFound = true; 
          break; 
       } 
     } 
     
     if (!isFound && val === "TRUE") { 
         targetSheet.appendRow([dateVal, shopVal, taskName, assignee, "", true]); 
         targetSheet.getRange(targetSheet.getLastRow(), 6).insertCheckboxes(); 
     } 
   } 
 
   // 2. [아무 개인 시트] 에서 체크했을 때 -> [원본 시트] 로 동기화 
   else { 
     var col = range.getColumn(); 
     var row = range.getRow(); 
     var headerCheck = sheet.getRange(1, 6).getDisplayValue(); 
     
     if (col === 6 && row > 1 && headerCheck === "종료여부") { 
        var dateVal = sheet.getRange(row, 1).getDisplayValue(); 
        var taskName = sheet.getRange(row, 3).getDisplayValue(); 
        var assignee = sheet.getRange(row, 4).getDisplayValue(); 
        
        var orgSheet = null; 
        for (var i = 0; i < orgNames.length; i++) { 
          orgSheet = e.source.getSheetByName(orgNames[i]); 
          if (orgSheet) break; 
        } 
        if (!orgSheet) return; 
        
        var orgData = orgSheet.getDataRange().getDisplayValues(); 
        
        for (var r = 5; r < orgData.length; r++) { 
          if (orgData[r][0] === dateVal) { 
             for (var c = 1; c < orgData[r].length; c++) { 
                if (orgData[r][c] === assignee && orgData[2][c] === taskName) { 
                   orgSheet.getRange(r + 1, c + 2).setValue(val === "TRUE"); 
                   return; 
                } 
             } 
          } 
        } 
     } 
   } 
 } 
 ``` 
 </div> 
 </details> 
 
 🛠️ 빌드 (EXE 파일 만들기) 
 코드를 수정하고 다시 .exe 파일로 만들고 싶다면, 루트 디렉토리에서 아래 명령어를 실행하세요. 
 
 ```bash 
 pyinstaller --noconsole --onefile --name "ShiftSync_v4.4" gui_main.py 
 ``` 
 --noconsole: 실행 시 검은색 터미널(CMD) 창을 숨깁니다. 
 
 빌드가 완료되면 dist/ 폴더 안에 실행 파일이 생성됩니다. 
 
 📝 릴리즈 노트 (Change Log) 
 v4.4: 프로그램 명칭 간소화('모던 UI 에디션' 제거), 환경설정 창 메인 통합, 포커스 버그 픽스 
 
 v4.1: 모던 UI 입력란의 플레이스홀더(안내 문구) 색상 버그 수정 및 포커스 로직 개선 
 
 v4.0: CustomTkinter 라이브러리 도입으로 UI 전면 개편 (세련된 버튼 및 색상 테마 적용) 
 
 v3.0: 구글 시트 대상 주소(URL) 입력란 추가 및 설정 저장 기능 반영 
 
 v2.2: 전송 시 하단 탭 파스텔톤 자동 배색 기능 추가 
 
 v2.1: 개인별 탭 이름을 이름(근무요청) 형식으로 자동 생성하도록 개편 
 
 Created by mOOnster 
