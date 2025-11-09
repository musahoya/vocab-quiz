# 영수증 OCR 자동 정리 프로그램

영수증 이미지에서 자동으로 텍스트를 추출하고 엑셀 파일로 정리해주는 Python 프로그램입니다.

## ✨ 주요 기능

- **OCR 텍스트 추출**: EasyOCR을 사용한 한글 영수증 인식 최적화
- **자동 데이터 파싱**: 날짜, 금액, 상호명 자동 추출
- **카테고리 자동 분류**: 키워드 기반 지출 카테고리 자동 분류
- **엑셀 리포트 생성**: 다중 시트 및 차트가 포함된 전문적인 엑셀 파일
- **이미지 전처리**: OCR 정확도 향상을 위한 자동 이미지 전처리
- **일괄 처리**: 폴더 내 모든 영수증 이미지 한 번에 처리

## 📋 요구사항

- Python 3.8 이상
- 권장: NVIDIA GPU (선택사항, OCR 속도 향상)

## 🚀 설치 방법

### 1. 저장소 클론 (또는 다운로드)

```bash
git clone <repository-url>
cd receipt_organizer
```

### 2. 가상환경 생성 (권장)

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. 필수 패키지 설치

```bash
pip install -r requirements.txt
```

**첫 실행 시 추가 다운로드:**
- EasyOCR이 한글/영어 언어 모델을 자동으로 다운로드합니다 (~500MB)
- 인터넷 연결이 필요하며, 첫 실행 시 다소 시간이 걸릴 수 있습니다

### 4. (선택) GPU 가속 설정

GPU를 사용하려면 PyTorch with CUDA를 설치하세요:

```bash
# CUDA 11.8 예시
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

자세한 설치 방법은 [PyTorch 공식 사이트](https://pytorch.org/)를 참고하세요.

## 📖 사용 방법

### 기본 사용법

1. `receipts` 폴더에 영수증 이미지 파일 (jpg, png) 추가
2. 프로그램 실행:

```bash
python main.py
```

3. `output` 폴더에서 생성된 엑셀 파일 확인

### 명령줄 옵션

```bash
# 특정 폴더 지정
python main.py -i ./my_receipts

# 출력 파일명 지정
python main.py -o 2024년_1월_영수증.xlsx

# GPU 사용 (CUDA 설치 필요)
python main.py --gpu

# 이미지 전처리 비활성화
python main.py --no-preprocess

# 카테고리 설정 파일 사용
python main.py -c category_config.json

# 상세 로그 출력
python main.py -v

# 도움말 보기
python main.py --help
```

### 사용 예시

```bash
# 예시 1: 1월 영수증 처리
python main.py -i ./receipts/2024_01 -o 2024년_1월_영수증.xlsx

# 예시 2: GPU 가속 사용
python main.py -i ./receipts --gpu

# 예시 3: 커스텀 카테고리 규칙 사용
python main.py -c my_categories.json
```

## 📊 생성되는 엑셀 시트

1. **상세내역**: 모든 영수증의 세부 정보
   - 파일명, 날짜, 상호명, 금액, 카테고리

2. **카테고리별요약**: 카테고리별 통계
   - 총액, 건수, 평균금액, 비율
   - 파이 차트 포함

3. **월별요약**: 월별 지출 추이
   - 월별 총액, 건수, 평균금액
   - 막대 그래프 포함

4. **월별_카테고리별**: 교차 분석 피벗 테이블
   - 월별 × 카테고리별 지출 현황

## 🏷️ 카테고리 분류

기본 제공 카테고리:
- **식비**: 카페, 식당, 편의점, 베이커리 등
- **교통비**: 택시, 주유소, 주차, 대중교통 등
- **사무용품**: 문구점, 복사/인쇄 등
- **생활용품**: 마트, 생활용품점 등
- **의료**: 병원, 약국, 클리닉 등
- **통신비**: 통신사, 인터넷 요금 등
- **문화생활**: 영화, 공연, 서점, 헬스장 등
- **기타**: 분류되지 않은 항목

### 카테고리 커스터마이징

`category_config.json` 파일을 생성하여 카테고리를 커스터마이징할 수 있습니다:

```json
{
  "식비": ["스타벅스", "맥도날드", "CU", "GS25"],
  "교통비": ["택시", "주유소", "주차"],
  "사무용품": ["다이소", "문구점"],
  "기타": []
}
```

사용:
```bash
python main.py -c category_config.json
```

## 📁 프로젝트 구조

```
receipt_organizer/
├── main.py                 # 메인 실행 파일
├── ocr_processor.py        # OCR 처리 모듈
├── data_parser.py          # 데이터 파싱 모듈
├── excel_generator.py      # 엑셀 생성 모듈
├── requirements.txt        # 패키지 의존성
├── README.md              # 사용 가이드
├── receipts/              # 영수증 이미지 폴더
├── output/                # 생성된 엑셀 파일 폴더
└── *.log                  # 로그 파일
```

## 🔧 문제 해결

### 문제: OCR 인식률이 낮음

**해결책:**
1. 이미지 품질 확인 (선명도, 조명)
2. 이미지 전처리 활성화 (기본값)
3. 고해상도 이미지 사용

### 문제: 날짜/금액이 추출되지 않음

**해결책:**
1. 로그 파일 확인 (`receipt_organizer.log`)
2. 영수증 형식이 너무 특이한 경우 수동 수정
3. 원본 텍스트는 '상세내역' 시트의 raw_text 열에서 확인 가능

### 문제: 메모리 부족 오류

**해결책:**
1. 이미지를 작은 배치로 나눠서 처리
2. GPU 메모리가 부족한 경우 `--gpu` 옵션 제거
3. 이미지 크기 축소

### 문제: GPU 사용이 안됨

**해결책:**
1. CUDA 설치 확인
2. PyTorch with CUDA 설치 확인
3. GPU 드라이버 업데이트

## 📝 로그 파일

프로그램 실행 시 다음 로그 파일이 생성됩니다:
- `receipt_organizer.log`: 전체 프로세스 로그
- `receipt_ocr.log`: OCR 처리 상세 로그

오류 발생 시 로그 파일을 확인하세요.

## 🧪 테스트

각 모듈은 개별적으로 테스트할 수 있습니다:

```bash
# OCR 프로세서 테스트
python ocr_processor.py

# 데이터 파서 테스트
python data_parser.py

# 엑셀 생성기 테스트
python excel_generator.py
```

## 💡 사용 팁

1. **영수증 사진 촬영 팁:**
   - 정면에서 촬영
   - 충분한 조명 확보
   - 그림자 최소화
   - 영수증을 평평하게 펴서 촬영

2. **처리 성능 향상:**
   - GPU 사용 (--gpu 옵션)
   - 고해상도가 필요 없는 경우 이미지 크기 축소
   - 대량 처리 시 배치 단위로 나눠서 처리

3. **정확도 향상:**
   - 이미지 전처리 활성화 (기본값)
   - 영수증 품질이 좋은 이미지 사용
   - 잘못 인식된 항목은 엑셀에서 직접 수정

4. **데이터 관리:**
   - 월별로 폴더를 나눠서 관리
   - 정기적으로 백업
   - 카테고리 규칙을 지속적으로 업데이트

## 🔄 업데이트 예정 기능

- [ ] GUI 인터페이스 (tkinter)
- [ ] 웹 인터페이스 (Flask/FastAPI)
- [ ] 더 많은 OCR 엔진 지원 (Tesseract, Cloud Vision API)
- [ ] 다국어 지원 확대
- [ ] PDF 영수증 지원
- [ ] 자동 이메일 리포트 발송
- [ ] 데이터베이스 연동

## 📄 라이선스

이 프로젝트는 MIT 라이선스를 따릅니다.

## 🤝 기여

버그 리포트, 기능 제안, Pull Request를 환영합니다!

## 📞 문의

문제가 발생하거나 질문이 있으시면 이슈를 등록해주세요.

---

**즐거운 영수증 정리 되세요! 😊**
